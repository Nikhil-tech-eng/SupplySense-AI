$ErrorActionPreference = 'Stop'
$project = 'C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense'
$py = Join-Path $project '.venv\Scripts\python.exe'
$proc = Start-Process -FilePath $py -ArgumentList '-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory $project -PassThru -NoNewWindow
Start-Sleep -Seconds 12
try {
    $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/forecast/tft-predict?model=TFT' -TimeoutSec 120
    Write-Output ('STATUS=' + $r.StatusCode)
    Write-Output ($r.Content.Substring(0, 2000))
}
catch {
    Write-Output ('EXCEPTION=' + $_.Exception.Message)
    if ($_.Exception.Response -ne $null) {
        $sr = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        Write-Output ($sr.ReadToEnd())
    }
}
finally {
    if ($null -ne $proc -and -not $proc.HasExited) {
        Stop-Process -Id $proc.Id -Force
    }
}
