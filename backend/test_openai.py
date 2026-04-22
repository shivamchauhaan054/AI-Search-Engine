
import asyncio
import os
from dotenv import load_dotenv
load_dotenv('.env', override=True)
from openai import AsyncOpenAI

async def main():
    api_key = os.getenv("OPENAI_API_KEY")
    print(f"API Key present: {bool(api_key)}")
    if api_key:
        print(f"API Key prefix: {api_key[:5]}...")
    
    if not api_key:
        print("No API Key found!")
        return

    client = AsyncOpenAI(api_key=api_key)
    print("Client created.")
    
    try:
        print("Generating embedding...")
        resp = await client.embeddings.create(
            input="test",
            model="text-embedding-3-small"
        )
        print("Embedding success!")
        print(f"Dimensions: {len(resp.data[0].embedding)}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
