<#
Laptop entry point for the private EC2 demo. Configure current addresses after
each start; no AWS CLI, Kubernetes admin config or app secret is installed here.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('Configure','Sync','Status','Reset','Serve','Recovery','Scaling','FixedOne','FixedTwo','Shell','CopyGrafanaPassword','Export')]
    [string]$Action,
    [string]$InfrastructureAddress,
    [string]$ComputeAddress
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$folder = Join-Path $repo 'artifacts/demo'
$settingsPath = Join-Path $folder 'connection.json'
New-Item -ItemType Directory -Force -Path $folder | Out-Null

if ($Action -eq 'Configure') {
    foreach ($address in @($InfrastructureAddress,$ComputeAddress)) {
        $parsedAddress = $null
        if (-not [System.Net.IPAddress]::TryParse($address,[ref]$parsedAddress) -or $parsedAddress.AddressFamily -ne 'InterNetwork') {
            throw 'Supply both current EC2 public IPv4 addresses. Read them from the instances, not old stack outputs.'
        }
    }
    $trusted = Join-Path $repo 'artifacts/aws-planning/known_hosts'
    $fingerprints = @{
        Infrastructure = 'SHA256:LOhMoPOMIpjgVMJhc0ZXeAqPM7oH4w1QZ9yvu7hL/K0'
        Compute = 'SHA256:0fVzz88iV6ggGyx6sO2MLxEF/xOndJ2fUT0gn7s9u9U'
    }
    $keys = @{}
    foreach ($line in (Get-Content -LiteralPath $trusted)) {
        $fields = $line -split '\s+'
        if ($fields.Length -lt 3 -or $fields[1] -ne 'ssh-ed25519') { continue }
        $hasher = [System.Security.Cryptography.SHA256]::Create()
        try { $hash = 'SHA256:' + [Convert]::ToBase64String($hasher.ComputeHash([Convert]::FromBase64String($fields[2]))).TrimEnd('=') }
        finally { $hasher.Dispose() }
        foreach ($role in $fingerprints.Keys) {
            if ($hash -eq $fingerprints[$role]) { $keys[$role] = "$($fields[1]) $($fields[2])" }
        }
    }
    if ($keys.Count -ne 2) { throw 'Trusted host keys are missing. Verify current EC2 console fingerprints before continuing.' }
    $known = Join-Path $folder 'known_hosts'
    [IO.File]::WriteAllLines($known,@("$InfrastructureAddress $($keys.Infrastructure)","$ComputeAddress $($keys.Compute)"),[Text.UTF8Encoding]::new($false))
    $key = Join-Path $repo 'artifacts/aws-planning/operator-key'
    if (-not (Test-Path -LiteralPath $key)) { throw 'Dedicated SSH private key is missing; do not create a replacement for existing instances.' }
    $settings = @{Infrastructure=$InfrastructureAddress;Compute=$ComputeAddress;Key=$key;KnownHosts=$known}
    [IO.File]::WriteAllText($settingsPath,($settings | ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    Write-Output 'Configured current endpoints using the original authenticated host keys. No private key was copied or displayed.'
    exit 0
}
if (-not (Test-Path -LiteralPath $settingsPath)) { throw 'Run Configure with the current instance public addresses first.' }
$settings = Get-Content -Raw -LiteralPath $settingsPath | ConvertFrom-Json
$sshOptions = @('-i',$settings.Key,'-o',"UserKnownHostsFile=$($settings.KnownHosts)",'-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=15','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=3')
$target = "ubuntu@$($settings.Infrastructure)"
$remoteRepo = '/home/ubuntu/timesheet-lab'

function Invoke-DemoRemote([string]$command) {
    & ssh @sshOptions $target $command
    if ($LASTEXITCODE -ne 0) { throw "Remote action failed (exit $LASTEXITCODE). Check readiness/network; Reset is available after an interrupted helper." }
}

switch ($Action) {
    'Sync' {
        $files = @('kubernetes_demo_support.py','demo_control.py','verify_kubernetes_recovery.py','verify_kubernetes_scaling.py') | ForEach-Object { Join-Path $PSScriptRoot $_ }
        & scp @sshOptions @files "${target}:${remoteRepo}/tools/"
        if ($LASTEXITCODE -ne 0) { throw 'Operator helper sync failed.' }
        Write-Output 'Synced operator helpers only; app images, data and secrets preserved.'
    }
    'Status' {
        Invoke-DemoRemote "sudo python3 $remoteRepo/tools/demo_control.py status"
        & ssh @sshOptions "ubuntu@$($settings.Compute)" 'systemctl is-active --quiet lab-session-stop.timer && TZ=America/Chicago systemctl list-timers lab-session-stop.timer --no-pager'
        if ($LASTEXITCODE -ne 0) { throw 'Compute timer check failed.' }
    }
    'Reset' { Invoke-DemoRemote "sudo python3 $remoteRepo/tools/demo_control.py reset" }
    'Serve' {
        & ssh @sshOptions -o ExitOnForwardFailure=yes -L 127.0.0.1:18080:127.0.0.1:18080 -L 127.0.0.1:13000:127.0.0.1:13000 -L 127.0.0.1:19090:127.0.0.1:19090 $target "exec sudo python3 $remoteRepo/tools/demo_control.py serve"
        if ($LASTEXITCODE -ne 0) { throw 'Browser tunnel ended or a local port is occupied. Close an older Serve terminal and retry.' }
    }
    'Recovery' { Invoke-DemoRemote "sudo python3 $remoteRepo/tools/verify_kubernetes_recovery.py --output /home/ubuntu/ec2-evidence/rehearsals" }
    'Scaling' { Invoke-DemoRemote "sudo python3 $remoteRepo/tools/verify_kubernetes_scaling.py --repository $remoteRepo --output /home/ubuntu/ec2-evidence/rehearsals" }
    'FixedOne' { Invoke-DemoRemote "sudo python3 $remoteRepo/tools/verify_kubernetes_scaling.py --mode fixed-one --repository $remoteRepo --output /home/ubuntu/ec2-evidence/rehearsals" }
    'FixedTwo' { Invoke-DemoRemote "sudo python3 $remoteRepo/tools/verify_kubernetes_scaling.py --mode fixed-two --repository $remoteRepo --output /home/ubuntu/ec2-evidence/rehearsals" }
    'Shell' { & ssh @sshOptions -t $target }
    'CopyGrafanaPassword' {
        $password = & ssh @sshOptions $target 'sudo /usr/local/bin/k3s kubectl -n timesheet-lab get secret lab-secrets -o jsonpath={.data.GRAFANA_PASSWORD}'
        if ($LASTEXITCODE -ne 0) { throw 'Private Grafana credential retrieval failed.' }
        [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String(($password -join '').Trim())) | Set-Clipboard
        Write-Output 'Grafana password copied privately. Username: admin. Paste in Grafana, then clear clipboard; do not project credential commands.'
    }
    'Export' {
        Invoke-DemoRemote 'sudo tar -czf /home/ubuntu/demo-evidence.tar.gz -C /home/ubuntu ec2-evidence'
        $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
        $archive = Join-Path $folder "evidence-$stamp.tar.gz"
        & scp @sshOptions "${target}:/home/ubuntu/demo-evidence.tar.gz" $archive
        if ($LASTEXITCODE -ne 0) { throw 'Evidence download failed; remote evidence is preserved.' }
        $remoteHash = & ssh @sshOptions $target 'sha256sum /home/ubuntu/demo-evidence.tar.gz'
        if ($LASTEXITCODE -ne 0) { throw 'Remote archive checksum could not be read.' }
        $localHash = Get-FileHash -LiteralPath $archive -Algorithm SHA256
        if ($localHash.Hash -ne (($remoteHash -join '').Split(' ')[0])) {
            throw 'Evidence checksum mismatch. Keep the remote copy and retry Export.'
        }
        $localHash
        Write-Output 'Evidence download matches the remote SHA-256 checksum.'
    }
}
