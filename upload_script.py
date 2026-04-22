import requests
from pathlib import Path

file_path = r"c:\Users\Dell\Desktop\gusto-dash\data3.csv"
url = "http://localhost:8000/products/upload"

try:
    with open(file_path, "rb") as f:
        files = {"file": ("data3.csv", f, "text/csv")}
        headers = {"X-Merchant-ID": "test_merchant"}
        response = requests.post(url, files=files, headers=headers)
        
        print(f"Status Code: {response.status_code}")
        try:
            print(response.json())
        except Exception:
            print(response.text)
            
except Exception as e:
    print(f"Error: {e}")
