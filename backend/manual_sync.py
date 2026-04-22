
import requests
import asyncio
import os
from dotenv import load_dotenv

load_dotenv('.env')

# Need to manually sync because the seed script only updated Mongo
# We need to hit the API as the USER to trigger background sync

def trigger_sync():
    # We don't have the user's token easily for the API call...
    # But wait, we can just run a script that uses the SERVICE directly?
    
    # Actually, let's use the internal services directly since we are in the backend env
    from ai_orchestrator_core.services.vector_db import get_vector_db_service
    from ai_orchestrator_core.services.llm_service import get_llm_service
    from ai_orchestrator_core.services.db_service import init_db
    from ai_orchestrator_core.adapters.base_adapter import get_adapter
    
    # Mocking Sync Logic
    async def run_sync():
        await init_db() # Connect Mongo
        adapter = get_adapter()
        vector_db = get_vector_db_service()
        llm_service = get_llm_service()
        
        # User ID for MongoDB Query (Clerk ID)
        merchant_id = "user_3894WuWUj7VK9J1IQbT7gSNyVVa"
        # TARGET User ID for Vector Namespace (Email)
        # This aligns with the new logic in deps.py
        target_namespace = "sksingh887378barat@gmail.com"
        
        print(f"Syncing DB(Merchant={merchant_id}) -> Pinecone(Namespace={target_namespace})")
        products = await adapter.get_products(limit=50, merchant_id=merchant_id)
        print(f"Found {len(products)} products in Mongo to sync.")
        
        if not products:
            return

        texts = []
        for p in products:
             text = f"{p.title} {p.description} {p.category.value}"
             texts.append(text)
        
        print("Generating embeddings (this may take a moment)...")
        # Generate 1 by 1 or batch? LLM service supports batch
        embeddings = await llm_service.generate_embeddings_batch(texts)
        
        print(f"Upserting {len(embeddings)} vectors to namespace: {target_namespace}")
        await vector_db.upsert_products(products, embeddings, namespace=target_namespace)
        print("Sync Complete!")

    asyncio.run(run_sync())

if __name__ == "__main__":
    trigger_sync()
