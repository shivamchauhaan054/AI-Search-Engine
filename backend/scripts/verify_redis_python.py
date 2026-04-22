import asyncio
import redis.asyncio as redis
import os
from dotenv import load_dotenv

load_dotenv()

# URL from .env (or hardcoded for testing as per user input)
REDIS_URL = "redis://default:S3cG2ozqZmGIQDHgS4LZPWHSut516F7H@redis-16671.c305.ap-south-1-1.ec2.cloud.redislabs.com:16671"

async def test_redis():
    print(f"Connecting to Redis: {REDIS_URL.split('@')[-1]}...")
    try:
        client = redis.from_url(
            REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            socket_timeout=5.0 
        )
        
        print("Pinging...")
        await client.ping()
        print("Ping successful!")
        
        print("Setting key...")
        await client.set("py_test", "hello_py")
        
        print("Getting key...")
        val = await client.get("py_test")
        print(f"Got value: {val}")
        
        await client.aclose()
        print("Closed.")
        
    except Exception as e:
        print(f"Redis Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_redis())
