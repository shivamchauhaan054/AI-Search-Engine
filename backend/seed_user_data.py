
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
import uuid

load_dotenv('.env')

async def seed_data():
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("MONGODB_DATABASE")
    
    print(f"Connecting to {db_name}...")
    client = AsyncIOMotorClient(mongo_uri)
    db = client[db_name]
    
    # 1. Find the target user (Merchant)
    # We'll take the most recently created merchant
    # or one that looks like a Clerk user (starts with user_)
    merchants = await db.merchants.find({}).sort("_id", -1).to_list(length=10)
    
    target_merchant_id = None
    for m in merchants:
        if str(m.get("_id")).startswith("user_"): # Clerk IDs usually
            target_merchant_id = m.get("_id")
            break
    
    # Fallback: Just take the last one if no Clerk ID found
    if not target_merchant_id and merchants:
         target_merchant_id = merchants[0].get("_id")
         
    if not target_merchant_id:
        print("No merchant found to seed data for.")
        return

    print(f"Seeding data for Merchant ID: {target_merchant_id}")

    # 2. Check if they already have products
    existing_count = await db.products.count_documents({"merchant_id": target_merchant_id})
    if existing_count > 5:
        print(f"Merchant already has {existing_count} products. Skipping seed.")
        return

    # 3. Get Source Data (Global or Demo products)
    # Find products that have DIFFERENT merchant_id or None
    # We will copy 30 products
    source_products = await db.products.find({
        "merchant_id": {"$ne": target_merchant_id} 
    }).limit(30).to_list(length=30)
    
    if not source_products:
        print("No source products found to copy from.")
        return

    print(f"Found {len(source_products)} source products to copy.")
    
    products_to_insert = []
    for p in source_products:
        new_p = p.copy()
        new_p.pop("_id", None) # Default Mongo ID
        new_p["id"] = str(uuid.uuid4()) # New Unique ID for this user's copy
        new_p["merchant_id"] = target_merchant_id # Assign to user
        products_to_insert.append(new_p)

    if products_to_insert:
        result = await db.products.insert_many(products_to_insert)
        print(f"Successfully inserted {len(result.inserted_ids)} seed products.")

        # 4. Trigger Sync (Optional - usually API handles this)
        # We can't easily trigger the API background task from here without calling the API.
        # But for 'Trending' and 'List' (Mongo-based), this is enough!
        # For 'AI Search' (Vector), they might need to run /products/sync endpoint.
        print("NOTE: You may need to call POST /products/sync to update Vector DB for search.")

if __name__ == "__main__":
    asyncio.run(seed_data())
