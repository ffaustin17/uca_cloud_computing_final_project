<# Local Gate 3 control client. The controller continues after this command exits. #>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Status','Window','Start','Set','Pause','Resume','Drain','Stop','Publisher','Export')][string]$Action,
    [string]$Url = 'http://127.0.0.1:49010',
    [string]$TokenFile = 'artifacts/demo-control/operator.token',
    [ValidateSet('normal','busy','burst')][string]$Profile,
    [double]$IntervalSeconds,
    [ValidateSet('alice','bob','charlie')][string[]]$Personas,
    [int]$SeparateRequests,
    [double]$DurationSeconds,
    [int]$MaxRequests,
    [int]$MaxOutstandingTasks,
    [int]$BatchSize,
    [ValidateSet('true','false')][string]$PublisherPaused,
    [double]$LeaseSeconds,
    [switch]$Defaults,
    [double]$WaitSeconds = 20,
    [string]$Output
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo 'backend/.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Install the backend development environment first.' }
$cliArgs = @('-m', 'timesheet_lab.demo.control_cli', $Action.ToLowerInvariant(), '--url', $Url, '--token-file', $TokenFile, '--wait-seconds', [string]$WaitSeconds)
$mapping = @{
    Profile='profile'; IntervalSeconds='interval-seconds'; SeparateRequests='separate-requests';
    DurationSeconds='duration-seconds'; MaxRequests='max-requests'; MaxOutstandingTasks='max-outstanding-tasks';
    BatchSize='batch-size'; PublisherPaused='publisher-paused'; LeaseSeconds='lease-seconds'; Output='output'
}
foreach ($key in $mapping.Keys) {
    if ($PSBoundParameters.ContainsKey($key)) {
        $cliArgs += ('--' + $mapping[$key])
        $cliArgs += [string]$PSBoundParameters[$key]
    }
}
if ($Personas) { $cliArgs += '--personas'; $cliArgs += $Personas }
if ($Defaults) { $cliArgs += '--defaults' }
Push-Location $repo
try {
    & $python @cliArgs
    if ($LASTEXITCODE -ne 0) { throw "Demo control exited with code $LASTEXITCODE. Inspect Status before retrying." }
} finally { Pop-Location }
