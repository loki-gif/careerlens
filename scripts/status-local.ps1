$ErrorActionPreference = 'Stop'
foreach ($port in 8000,5173) {
    $listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    if (!$listener) {
        Write-Output "Port $port is free"
        continue
    }
    Write-Output "Port $port already has a listener (PID $($listener.OwningProcess)). Do not launch a duplicate."
    try {
        if ($port -eq 8000) {
            $health = Invoke-RestMethod http://127.0.0.1:8000/health -TimeoutSec 5
            if ($health.api_version -ne 'v1' -or $health.status -ne 'ok') {throw 'unknown'}
            $config = Invoke-RestMethod http://127.0.0.1:8000/api/v1/configuration -TimeoutSec 5
            Write-Output "CareerLens API $($health.application_version) reachable. Extraction configured $($config.external_extraction_configured). Generation configured $($config.external_recommendations_configured)."
            Write-Output "Schema support $($config.strict_schema_support). Provider authentication and reachability unverified. No processing authorized by this check."
        } else {
            $page = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5173/ -TimeoutSec 5
            if ($page.Content -notmatch '<title>CareerLens') {throw 'unknown'}
            Write-Output 'CareerLens frontend reachable at http://127.0.0.1:5173/'
        }
    } catch {Write-Warning "Could not verify CareerLens on $port. Check the original terminal."}
}
