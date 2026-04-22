import time
import requests
import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://localhost:8000"

def test_search_performance(query="running shoes"):
    print(f"\n--- Benchmarking Search: '{query}' ---")
    
    # First Request (Cache Miss)
    start_time = time.time()
    try:
        response = requests.post(f"{BASE_URL}/search", json={"query": query})
        response.raise_for_status()
        data = response.json()
        duration_1 = (time.time() - start_time) * 1000
        print(f"1st Request (Uncached): {duration_1:.2f} ms")
        
        # Second Request (Should be Cache Hit)
        start_time = time.time()
        response = requests.post(f"{BASE_URL}/search", json={"query": query})
        response.raise_for_status()
        data = response.json()
        duration_2 = (time.time() - start_time) * 1000
        print(f"2nd Request (Cached):   {duration_2:.2f} ms")
        print(f"Cache Hits: {data.get('cache_hits')}")
        
        improvement = duration_1 - duration_2
        if improvement > 0:
             print(f"Speedup: {duration_1 / duration_2:.1f}x faster")
        else:
             print("No speedup detected. Cache might not be working.")
             
    except Exception as e:
        print(f"Error during benchmark: {e}")

if __name__ == "__main__":
    # Wait a bit for service to potentially warm up
    print("Ensuring service is reachable...")
    try:
        requests.get(f"{BASE_URL}/health")
        test_search_performance("laptop")
        test_search_performance("red dress")
    except:
        print("Service not reachable. Is uvicorn running?")
