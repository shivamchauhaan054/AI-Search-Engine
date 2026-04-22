
import requests
import asyncio

URL = "http://localhost:8000/products/upload"
FILE_PATH = "debug_data.csv"

def create_dummy_csv():
    with open(FILE_PATH, "w") as f:
        f.write("title,description,price,category\n")
        f.write("Debug Product,A test product for debugging,19.99,Electronics\n")

def test_upload():
    create_dummy_csv()
    files = {'file': open(FILE_PATH, 'rb')}
    
    # We need a token? Backend says depends(get_current_active_user)
    # If auth is enabled, this will fail 401. 
    # Let's check if we can get a token or if we need to mock it/disable it for test.
    # For quick check, we assume user is authenticated or we can login.
    # Actually, let's just try and see if we get 401 or Connection Refused.
    # Connection Refused = Server down/Network issue.
    # 401 = Server UP.
    
    try:
        print(f"Attempting upload to {URL}...")
        response = requests.post(URL, files=files)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_upload()
