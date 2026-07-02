$ErrorActionPreference = 'Stop'
$repo = 'C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense'

Get-CimInstance Win32_Process |
    Where-Object {
        $_.Name -match 'python' -and $_.CommandLine -match 'uvicorn.*backend.main:app'
    } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

Set-Location $repo
Write-Host 'Starting SupplySense API on http://127.0.0.1:8000'
& "$repo\.venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --log-level debug
