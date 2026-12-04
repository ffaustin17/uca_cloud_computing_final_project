<# Start a detached local recovery guardian; reconnect with Status or request Restore. #>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Start','Status','Restore','Stop','Recover')][string]$Action,
    [string]$ConfigFile = 'artifacts/demo-control/recovery.json',
    [ValidateSet('publisher','broker','worker')][string]$Scenario,
    [guid]$RunId,
    [int]$Requests = 8,
    [double]$IntervalSeconds = 2,
    [double]$HoldSeconds = 30,
    [double]$DrainSeconds = 300
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo 'backend/.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Install the backend development environment first.' }
$cliArgs = @('-m','timesheet_lab.demo.recovery',$Action.ToLowerInvariant(),'--config',$ConfigFile)
if ($Action -eq 'Start') {
    if (-not $Scenario) { throw 'Start requires -Scenario publisher, broker or worker.' }
    $cliArgs += @('--scenario',$Scenario,'--requests',[string]$Requests,'--interval-seconds',[string]$IntervalSeconds,'--hold-seconds',[string]$HoldSeconds,'--drain-seconds',[string]$DrainSeconds)
} else {
    if (-not $PSBoundParameters.ContainsKey('RunId')) { throw 'Supply the RunId returned by Start.' }
    $cliArgs += @('--run-id',[string]$RunId)
}
Push-Location $repo
try {
    & $python @cliArgs
    if ($LASTEXITCODE -ne 0) { throw "Recovery command exited with code $LASTEXITCODE. Inspect Status and the evidence directory." }
} finally { Pop-Location }
