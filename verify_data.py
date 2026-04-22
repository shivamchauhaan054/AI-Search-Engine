import requests
import json

base_url = "http://localhost:8000/products"

try:
    # 1. List products to get an ID
    response = requests.get(base_url, params={"limit": 1})
    if response.status_code != 200:
        print(f"List Products Failed: {response.text}")
        exit()
        
    data = response.json()
    products = data.get("products", [])
    
    if not products:
        print("No products found!")
        exit()
        
    product_id = products[0]['id']
    print(f"Checking Product ID: {product_id}")
    
    # 2. Get Product Details
    detail_response = requests.get(f"{base_url}/{product_id}")
    if detail_response.status_code != 200:
        print(f"Get Product Details Failed: {detail_response.text}")
        exit()
    
    product_detail = detail_response.json()
    
    # 3. Check for metadata fields (The API might not return metadata in the standard response model!)
    # I need to check if the ProductResponse model includes metadata.
    # Looking at products.py code previously, ProductResponse did NOT include metadata.
    # Wait, I didn't update ProductResponse in products.py? 
    # The Product schema in state_schema.py HAS metadata, but ProductResponse in products.py MIGHT NOT.
    
    print("Product Detail Keys:", product_detail.keys())
    # print(json.dumps(product_detail, indent=2))
    
    # If metadata is missing in response, I might need to update ProductResponse model too to see it.
    # But for now let's see what we get.
    
except Exception as e:
    print(f"Error: {e}")
