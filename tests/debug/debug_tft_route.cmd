@echo off
cd /d "C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense"
for /f "tokens=2" %%p in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| findstr /I "python.exe"') do taskkill /F /PID %%p >nul 2>&1
for /f "tokens=2" %%p in ('tasklist /FI "IMAGENAME eq uvicorn.exe" /FO CSV ^| findstr /I "uvicorn.exe"') do taskkill /F /PID %%p >nul 2>&1
start "SupplySense API" /B ".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
ping -n 12 127.0.0.1 >nul
".venv\Scripts\python.exe" -c "import urllib.request; import json; url='http://127.0.0.1:8000/api/forecast/tft-predict?model=TFT'; r = urllib.request.urlopen(url, timeout=120); print('STATUS=' + str(r.status)); data = r.read().decode('utf-8'); print(data[:2000])"
