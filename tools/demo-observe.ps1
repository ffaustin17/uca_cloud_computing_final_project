<# Observe the local lab and deliver annotations while presenter terminals reconnect. #>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Start','Status','Stop')][string]$Action,
    [string]$ConfigFile = 'artifacts/demo-control/observer-config.json',
    [int]$Seconds = 3600
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo 'backend/.venv/Scripts/python.exe'
Push-Location $repo
try {
    & $python -m timesheet_lab.demo.observe $Action.ToLowerInvariant() --config $ConfigFile --seconds $Seconds
    if ($LASTEXITCODE -ne 0) { throw "Observer command exited with code $LASTEXITCODE." }
} finally { Pop-Location }
