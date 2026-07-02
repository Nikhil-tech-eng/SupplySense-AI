import subprocess
import sys
import time
import urllib.request
import urllib.error
import os

project_root = r"C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense"
python_exe = os.path.join(project_root, ".venv", "Scripts", "python.exe")
url = "http://127.0.0.1:8000/api/forecast/tft-predict?model=TFT"

proc = subprocess.Popen(
    [python_exe, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
    cwd=project_root,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
)

try:
    last_lines = ""
    for _ in range(120):
        try:
            with urllib.request.urlopen(url, timeout=12) as resp:
                body = resp.read().decode("utf-8")
                print(f"STATUS={resp.status}")
                print(body[:2000])
                break
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8")
            print(f"HTTP_ERROR={exc.code}")
            print(body[:2000])
            break
        except Exception:
            time.sleep(1)
            if proc.stdout is not None:
                chunk = proc.stdout.readline()
                if chunk:
                    last_lines += chunk
                    if len(last_lines) > 2000:
                        last_lines = last_lines[-2000:]
    else:
        print("TIMEOUT_WAITING_FOR_ENDPOINT")
    if proc.stdout is not None:
        print("SERVER_LOG_TAIL:")
        print(last_lines)
finally:
    proc.terminate()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=15)
