import asyncio
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_orchestrator_core.services.vector_db import get_vector_db_service
from ai_orchestrator_core.schemas.state_schema import Product, ProductCategory

async def test_saas_isolation():
    print("🧪 Starting SaaS Data Isolation Test...")
    
    # force use_mock=True to test logic without needing real pinecone keys for this script
    db = get_vector_db_service(use_mock=True)
    
    # Setup User A
    user_a_id = "user_A_123"
    prod_a = Product(
        id="prod_a_1",
        title="User A's Secret Shoe",
        description="Exclusive shoe for User A",
        price=100.0,
        category=ProductCategory.FOOTWEAR,
        tags=["shoe", "secret"]
    )
    vec_a = [0.1] * 768 # Mock vector
    
    # Setup User B
    user_b_id = "user_B_456"
    prod_b = Product(
        id="prod_b_1",
        title="User B's Hidden Laptop",
        description="Exclusive laptop for User B",
        price=1000.0,
        category=ProductCategory.ELECTRONICS,
        tags=["laptop", "hidden"]
    )
    vec_b = [0.9] * 768 # Mock vector significantly different? logic is mock DB uses simple list
    
    # 1. Upsert Data
    print(f"📥 Upserting Product A for {user_a_id}...")
    await db.upsert_products([prod_a], [vec_a], namespace=user_a_id)
    
    print(f"📥 Upserting Product B for {user_b_id}...")
    await db.upsert_products([prod_b], [vec_b], namespace=user_b_id)
    
    # 2. Verify Isolation
    print("\n🔍 Verifying User A ONLY sees Product A...")
    # Search for "Secret Shoe" (using vec_a) as User A
    results_a = await db.search(vec_a, top_k=10, namespace=user_a_id)
    
    found_ids_a = [r['id'] for r in results_a]
    print(f"   User A Results: {found_ids_a}")
    
    if "prod_a_1" in found_ids_a and "prod_b_1" not in found_ids_a:
        print("   ✅ User A isolation PASSED")
    else:
        print("   ❌ User A isolation FAILED")
        
    print("\n🔍 Verifying User B ONLY sees Product B...")
    # Search for "Hidden Laptop" (using vec_b) as User B
    results_b = await db.search(vec_b, top_k=10, namespace=user_b_id)
    
    found_ids_b = [r['id'] for r in results_b]
    print(f"   User B Results: {found_ids_b}")
    
    if "prod_b_1" in found_ids_b and "prod_a_1" not in found_ids_b:
         print("   ✅ User B isolation PASSED")
    else:
         print("   ❌ User B isolation FAILED")

    print("\n🔍 Verifying Cross-Tenant Leakage...")
    # User A tries to search for User B's laptop vector
    leak_results = await db.search(vec_b, top_k=10, namespace=user_a_id)
    leak_ids = [r['id'] for r in leak_results]
    print(f"   User A searching for B's vector: {leak_ids}")
    
    if "prod_b_1" not in leak_ids:
        print("   ✅ No leakage detected")
    else:
        print("   ❌ LEAKAGE DETECTED: User A found User B's product!")

if __name__ == "__main__":
    asyncio.run(test_saas_isolation())
