
import requests
import asyncio

URL = "http://localhost:8001/products/upload"
FILE_PATH = "debug_data.csv"

def create_dummy_csv():
    with open(FILE_PATH, "w") as f:
        f.write("title,description,price,category\n")
        f.write("Debug Product 8001,A test product for 8001,29.99,Electronics\n")

def test_upload():
    create_dummy_csv()
    files = {'file': open(FILE_PATH, 'rb')}
    
    try:
        print(f"Attempting upload to {URL}...")
        response = requests.post(URL, files=files)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_upload()
