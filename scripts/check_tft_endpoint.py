import urllib.request
import urllib.error

url = "http://127.0.0.1:8000/api/forecast/tft-predict?model=TFT"

try:
    with urllib.request.urlopen(url, timeout=120) as resp:
        body = resp.read().decode("utf-8")
        print("STATUS", resp.status)
        print(body[:2000])
except urllib.error.HTTPError as exc:
    print("HTTP_ERROR", exc.code)
    print(exc.read().decode("utf-8")[:2000])
except Exception:
    import traceback
    traceback.print_exc()
