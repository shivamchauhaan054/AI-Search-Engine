
import requests
import sys

try:
    print("Testing /health endpoint...")
    response = requests.get("http://localhost:8000/health", timeout=5)
    print(f"Status: {response.status_code}")
    print(f"Body: {response.text}")
except Exception as e:
    print(f"Health check failed: {e}")
    sys.exit(1)
