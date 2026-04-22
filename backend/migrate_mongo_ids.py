
import asyncio
import os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv('.env')

async def migrate_ids():
    uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("MONGODB_DATABASE", "ecommerce")
    
    if not uri:
        print("Error: MONGODB_URI not set")
        return

    client = AsyncIOMotorClient(uri)
    db = client[db_name]
    
    print(f"Connected to {db_name}")
    
    # Iterate all users
    users_cursor = db.users.find({})
    async for user in users_cursor:
        clerk_id = user.get("clerkId")
        email = user.get("email")
        
        if clerk_id and email:
            print(f"Processing User: {email} (ClerkID: {clerk_id})")
            
            # Check products with Clerk ID
            count_clerk = await db.products.count_documents({"merchant_id": clerk_id})
            
            if count_clerk > 0:
                print(f"  Found {count_clerk} products with Clerk ID. Migrating to Email...")
                
                result = await db.products.update_many(
                    {"merchant_id": clerk_id},
                    {"$set": {"merchant_id": email}}
                )
                print(f"  Migrated {result.modified_count} products.")
            else:
                print("  No products found with Clerk ID (might already be migrated).")
                
            # Double check count with Email
            count_email = await db.products.count_documents({"merchant_id": email})
            print(f"  Total products for {email}: {count_email}")
            
    print("Migration Complete.")

if __name__ == "__main__":
    asyncio.run(migrate_ids())
