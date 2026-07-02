import sys
sys.path.insert(0, r'c:/Users/nikhi/OneDrive/Desktop/JavaRoadmap/Projects/SupplySense')
from backend.main import app
for route in app.routes:
    if 'auth' in str(getattr(route, 'path', '')):
        print(route.path, route.methods)
