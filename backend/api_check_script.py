
import os
import asyncio
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv('.env')

async def check_api():
    # Force the new key provided by the user
    api_key = os.getenv("OPENAI_API_KEY")
    os.environ["OPENAI_API_KEY"] = api_key

    print(f"Checking OpenAI API Key: {api_key[:10]}...")
    
    client = AsyncOpenAI(api_key=api_key)
    
    try:
        # Test Embedding Generation (Cheapest way to check quota/auth)
        print("Testing Embedding API...")
        response = await client.embeddings.create(
            input="Test string for API verification",
            model="text-embedding-3-small"
        )
        print("✅ Embedding API Success! Quota and Auth seem fine.")
        print(f"  - Model: {response.model}")
        print(f"  - Usage: {response.usage.total_tokens} tokens")
        
    except Exception as e:
        print(f"❌ OpenAI API Failed: {e}")
        if "insufficient_quota" in str(e):
             print("Please check your billing details at platform.openai.com/account/billing")

if __name__ == "__main__":
    asyncio.run(check_api())
