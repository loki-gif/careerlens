param([Parameter(Mandatory)][ValidateSet("api","web")][string]$Service)
$ErrorActionPreference = 'Stop'
$port = if ($Service -eq 'api') {8000} else {5173}
if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
    & "$PSScriptRoot/status-local.ps1"
    return
}
Push-Location (Split-Path $PSScriptRoot)
try {
    if ($Service -eq 'api') {
        $env:HF_HUB_OFFLINE = '1'
        & .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
    } else {
        Set-Location frontend
        npm.cmd run dev -- --host 127.0.0.1
    }
} finally {Pop-Location}
