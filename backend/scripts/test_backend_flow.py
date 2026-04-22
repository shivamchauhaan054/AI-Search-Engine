import requests
import pandas as pd
import io

BASE_URL = "http://127.0.0.1:8000"

def test_health():
    try:
        r = requests.get(f"{BASE_URL}/")
        print(f"Health check: {r.status_code}")
        print(r.json())
    except Exception as e:
        print(f"Health check failed: {e}")

def test_upload():
    # Create a dummy CSV
    df = pd.DataFrame({
        "title": ["Test Product 1", "Test Product 2"],
        "price": [10.5, 20.0],
        "category": ["clothing", "electronics"],
        "quantity": [100, 50]
    })
    
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_content = csv_buffer.getvalue()
    
    files = {
        'file': ('test_products.csv', csv_content, 'text/csv')
    }
    
    try:
        r = requests.post(f"{BASE_URL}/products/upload", files=files)
        print(f"Upload status: {r.status_code}")
        print(r.json())
    except Exception as e:
        print(f"Upload failed: {e}")

def test_list_products():
    try:
        r = requests.get(f"{BASE_URL}/products")
        print(f"List products status: {r.status_code}")
        data = r.json()
        print(f"Products found: {data.get('count', 0)}")
        for p in data.get('products', [])[:2]:
            print(f"- {p['title']} (${p['price']})")
    except Exception as e:
        print(f"List products failed: {e}")

if __name__ == "__main__":
    print("Testing Backend...")
    test_health()
    print("\nTesting Upload...")
    test_upload()
    print("\nTesting List...")
    test_list_products()
