<# Thin SSH client for the fresh EC2 demo; credentials and watchdogs stay remote. #>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Status','Serve','Window','Start','Set','Pause','Resume','Drain','Publisher','Automatic','FixedOne','RecoveryStart','RecoveryStatus','RecoveryRecover','Restore','CopyGrafanaPassword','CopyAppPassword','Shutdown')][string]$Action,
    [ValidateSet('normal','busy','burst')][string]$Profile,
    [double]$IntervalSeconds,
    [int]$DurationSeconds,
    [int]$MaxRequests,
    [int]$MaxOutstandingTasks,
    [int]$SeparateRequests,
    [int]$BatchSize,
    [ValidateSet('true','false')][string]$PublisherPaused,
    [int]$LeaseSeconds,
    [switch]$Defaults,
    [ValidateSet('publisher','broker','worker')][string]$Scenario,
    [guid]$RunId,
    [int]$Requests = 8,
    [int]$HoldSeconds = 30
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$connectionPath = Join-Path $repo 'artifacts/aws-rebuild-20261206/connection.json'
if (-not (Test-Path -LiteralPath $connectionPath)) { throw 'The fresh-cloud connection record is missing; refresh the approved instance addresses first.' }
$connection = Get-Content -LiteralPath $connectionPath -Raw | ConvertFrom-Json
$parsedAddress = $null
if (-not [System.Net.IPAddress]::TryParse($connection.Infrastructure,[ref]$parsedAddress) -or $parsedAddress.AddressFamily -ne 'InterNetwork') { throw 'Expected the recorded infrastructure IPv4 address.' }
$sshOptions = @('-i',$connection.Key,'-o',"UserKnownHostsFile=$($connection.KnownHosts)",'-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=15','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=3')
$target = "ubuntu@$($connection.Infrastructure)"
$remoteRepo = '/home/ubuntu/timesheet-lab'
$python = '/opt/timesheet/operator-venv/bin/python'
$prefix = "sudo env PYTHONPATH=$remoteRepo/backend/src TIMESHEET_KUBE_SCOPE_FILE=$remoteRepo/artifacts/cloud/cluster-scope.json $python"

function Invoke-Cloud([string]$Command) {
    & ssh @sshOptions $target $Command
    if ($LASTEXITCODE -ne 0) { throw "Cloud command failed (exit $LASTEXITCODE). Inspect Status; recovery guardians remain on the VM." }
}

if ($Action -eq 'Serve') {
    Write-Output 'Keep this terminal open. Ctrl+C closes browser forwarding.'
    Write-Output 'Application http://127.0.0.1:18080 | Grafana http://127.0.0.1:13000 | Prometheus http://127.0.0.1:19090'
    & ssh @sshOptions -o ExitOnForwardFailure=yes -N `
        -L 127.0.0.1:18080:127.0.0.1:18080 `
        -L 127.0.0.1:13000:127.0.0.1:13000 `
        -L 127.0.0.1:19090:127.0.0.1:19090 $target
    if ($LASTEXITCODE -ne 0) { throw 'Browser forwarding ended; check ports and instance readiness.' }
    exit 0
}
if ($Action -in @('CopyGrafanaPassword','CopyAppPassword')) {
    if ($Action -eq 'CopyGrafanaPassword') {
        $credential = & ssh @sshOptions $target 'sudo cat /home/ubuntu/timesheet-lab/artifacts/cloud/grafana-admin.password'
        if ($LASTEXITCODE -ne 0) { throw 'Unable to retrieve the private Grafana credential.' }
        ($credential -join '').Trim() | Set-Clipboard
        Write-Output 'Grafana password copied privately. Username: admin.'
    } else {
        $command = @'
sudo /opt/timesheet/operator-venv/bin/python -c 'import json; d=json.load(open("/home/ubuntu/timesheet-lab/artifacts/cloud/fixture.json"))["personas"]["alice"]; print(d["username"]); print(d["password"])'
'@
        $credential = @(& ssh @sshOptions $target $command)
        if ($LASTEXITCODE -ne 0 -or $credential.Count -ne 2) { throw 'Unable to retrieve the prepared application credential.' }
        $credential[1].Trim() | Set-Clipboard
        Write-Output "Application password copied privately. Username: $($credential[0])"
    }
    exit 0
}
if ($Action -in @('Status','Automatic','FixedOne','Shutdown')) {
    $operation = @{Status='status';Automatic='automatic';FixedOne='fixed-one';Shutdown='fixed-one'}[$Action]
    Invoke-Cloud "$prefix $remoteRepo/tools/cloud_runtime.py $operation"
    if ($Action -eq 'Shutdown') {
        $identity = & aws sts get-caller-identity --profile timesheet-lab --region us-east-2 --query Account --output text --no-cli-pager
        if ($LASTEXITCODE -ne 0 -or ($identity -join '').Trim() -ne $connection.ProjectId) { throw 'AWS identity differs from the approved project.' }
        & aws ec2 stop-instances --instance-ids @($connection.InstanceIds) --profile timesheet-lab --region us-east-2 --query 'StoppingInstances[].{ID:InstanceId,State:CurrentState.Name}' --output table --no-cli-pager
        if ($LASTEXITCODE -ne 0) { throw 'EC2 stop request failed; inspect actual instance state.' }
    }
    exit 0
}
if ($Action -in @('RecoveryStart','RecoveryStatus','RecoveryRecover','Restore')) {
    $operation = @{RecoveryStart='start';RecoveryStatus='status';RecoveryRecover='recover';Restore='restore'}[$Action]
    $arguments = @("$prefix $remoteRepo/tools/cloud_demo.py recovery $operation --config $remoteRepo/artifacts/cloud/recovery.json")
    if ($Action -eq 'RecoveryStart') {
        if (-not $Scenario) { throw 'RecoveryStart requires -Scenario publisher, broker or worker.' }
        $arguments += @('--scenario',$Scenario,'--requests',[string]$Requests,'--hold-seconds',[string]$HoldSeconds)
    } else {
        if (-not $PSBoundParameters.ContainsKey('RunId')) { throw 'Supply the RunId returned by RecoveryStart.' }
        $arguments += @('--run-id',[string]$RunId)
    }
    Invoke-Cloud ($arguments -join ' ')
    exit 0
}
$operation = $Action.ToLowerInvariant()
$arguments = @("$prefix -m timesheet_lab.demo.control_cli $operation --url http://127.0.0.1:19010 --token-file $remoteRepo/artifacts/cloud/operator.token")
$mapping = @{Profile='profile';IntervalSeconds='interval-seconds';DurationSeconds='duration-seconds';MaxRequests='max-requests';MaxOutstandingTasks='max-outstanding-tasks';SeparateRequests='separate-requests';BatchSize='batch-size';PublisherPaused='publisher-paused';LeaseSeconds='lease-seconds'}
foreach ($key in $mapping.Keys) {
    if ($PSBoundParameters.ContainsKey($key)) {
        $value = $PSBoundParameters[$key]
        if ($value -is [double]) { $value = $value.ToString([Globalization.CultureInfo]::InvariantCulture) }
        $arguments += @('--' + $mapping[$key],[string]$value)
    }
}
if ($Defaults) { $arguments += '--defaults' }
Invoke-Cloud ($arguments -join ' ')
