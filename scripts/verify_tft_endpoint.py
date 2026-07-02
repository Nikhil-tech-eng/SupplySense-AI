from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)
response = client.get('/api/forecast/tft-predict?model=TFT')
print('STATUS', response.status_code)
print('TEXT', response.text[:500])
try:
    data = response.json()
    print('TYPE', type(data).__name__)
    print('LEN', len(data) if isinstance(data, list) else 'n/a')
    if isinstance(data, list) and data:
        print('FIRST_ITEM', data[0])
except Exception as exc:
    print('JSON_ERROR', exc)
