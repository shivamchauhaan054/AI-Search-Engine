
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv('.env')

# CONSTANTS FROM LOGS/CONTEXT
CLERK_ID = "user_3894WuWUj7VK9J1IQbT7gSNyVVa"      # Frontend uses this for Mongo Queries
INTERNAL_ID = "69672ab5df59d8ae00095b31"           # Backend uses this for Vector Search Namespace
OLD_SEED_ID = "9cc3003a-ad8f-4ffe-bfcd-5105373ab8b5" # The ID we used in the previous seed script

async def fix_data():
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("MONGODB_DATABASE")
    
    print(f"Connecting to {db_name}...")
    client = AsyncIOMotorClient(mongo_uri)
    db = client[db_name]
    
    # 1. Update MongoDB Products to match Clerk ID (Frontend)
    print(f"Updating products from {OLD_SEED_ID} to {CLERK_ID}...")
    result = await db.products.update_many(
        {"merchant_id": OLD_SEED_ID},
        {"$set": {"merchant_id": CLERK_ID}}
    )
    print(f"Updated {result.modified_count} products in MongoDB.")
    
    # 2. Sync to Pinecone using Internal ID (Backend)
    # We need to fetch the products we just updated
    products_cursor = db.products.find({"merchant_id": CLERK_ID})
    products_dicts = await products_cursor.to_list(length=100)
    
    if not products_dicts:
        print("No products found to sync.")
        return

    print(f"Found {len(products_dicts)} products to sync to Pinecone.")
    
    # helper to convert dict to Product object structure expected by services
    from ai_orchestrator_core.schemas.state_schema import Product, ProductCategory
    
    products_objs = []
    for p in products_dicts:
        # safely handle category enum
        try:
            cat_val = p.get("category", "other")
            # if it's stored as enum name or value, handle it
            category = ProductCategory(cat_val)
        except:
            category = ProductCategory.OTHER
            
        products_objs.append(Product(
            id=p.get("id"), # Use the UUID string, not Mongo _id
            title=p.get("title", ""),
            description=p.get("description", ""),
            price=float(p.get("price", 0)),
            category=category,
            tags=p.get("tags", []),
            semantic_tags=p.get("semantic_tags", [])
        ))

    # Initialize Services
    from ai_orchestrator_core.services.vector_db import get_vector_db_service
    from ai_orchestrator_core.services.llm_service import get_llm_service
    from ai_orchestrator_core.adapters.base_adapter import get_adapter
    
    vector_db = get_vector_db_service()
    llm_service = get_llm_service()
    
    texts = [f"{p.title} {p.description} {p.category.value}" for p in products_objs]
    
    print("Generating embeddings via OpenAI...")
    try:
        embeddings = await llm_service.generate_embeddings_batch(texts)
        
        print(f"Upserting to Pinecone Namespace: {INTERNAL_ID}")
        await vector_db.upsert_products(
            products=products_objs,
            embeddings=embeddings,
            namespace=INTERNAL_ID
        )
        print("Pinecone Sync Complete!")
        
    except Exception as e:
        print(f"FAILED to sync to Pinecone: {e}")
        print("NOTE: MongoDB was updated, so 'Trending' and 'Listing' should work.")
        print("      'AI Search' will fail until OpenAI quota is restored.")

if __name__ == "__main__":
    asyncio.run(fix_data())
