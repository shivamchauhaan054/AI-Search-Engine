
import asyncio
import os
import sys

# Add current directory to path
sys.path.append(os.getcwd())

from dotenv import load_dotenv
load_dotenv('.env', override=True)

from ai_orchestrator_core.adapters.base_adapter import get_adapter
from ai_orchestrator_core.services.vector_db import get_vector_db_service
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.workflows.search_graph import run_search

async def main():
    with open("debug_output.txt", "w", encoding="utf-8") as f:
        def log(msg):
            print(msg)
            f.write(str(msg) + "\n")
            f.flush()
            
        log("--- STARTING DEBUG ---")
        
        # 1. Get Merchant ID from MongoDB
        adapter = get_adapter()
        merchant_id = None
        try:
            if hasattr(adapter, 'collection'):
                # List all merchants to see what we have
                merchants = await adapter.collection.distinct("merchant_id")
                log(f"Distinct Merchant IDs found in DB: {merchants}")
                
                if merchants:
                    merchant_id = merchants[0] # Use the first one
                    log(f"Using Merchant ID: {merchant_id}")
                    
                     # Check DB count
                    count = await adapter.count_products(merchant_id)
                    log(f"MongoDB Product Count for {merchant_id}: {count}")
                    
                else:
                    log("No merchant_id found in products collection.")
                    # Try finding ANY document
                    doc = await adapter.collection.find_one({})
                    log(f"Sample doc: {doc}")
            else:
                log("Adapter does not expose collection directly.")

        except Exception as e:
            log(f"Error getting merchant ID: {e}")
            
        if not merchant_id:
            log("ABORTING: No Merchant ID")
            return

        # 2. Check Vector DB
        log(f"\n--- CHECKING VECTOR DB (Namespace: {merchant_id}) ---")
        vector_db = get_vector_db_service()
        try:
            # Some vector DBs support stats
            if hasattr(vector_db, 'index'):
                 stats = vector_db.index.describe_index_stats()
                 log(f"Index Stats: {stats}")
                 if 'namespaces' in stats:
                     ns_stats = stats['namespaces'].get(merchant_id)
                     log(f"Namespace '{merchant_id}' stats: {ns_stats}")
            else:
                log("Vector DB does not support stats description directly.")

        except Exception as e:
            log(f"Error checking Vector DB: {e}")

        # 3. Test Embedding and Search
        log(f"\n--- TESTING SEARCH ---")
        query = "book" # Changed to book since user searched for user
        
        llm = get_llm_service()
        embedding = await llm.generate_embedding(query)
        log(f"Generated embedding dimensions: {len(embedding)}")
        
        results = await vector_db.search(embedding, top_k=5, namespace=merchant_id)
        log(f"Raw Vector Search Results: {len(results)}")
        for r in results:
            log(f" - {r.get('score')}: {r.get('metadata', {}).get('title')}")

        # 4. Test Workflow
        log(f"\n--- TESTING WORKFLOW ---")
        try:
            final_state = await run_search(
                query=query,
                user_id=merchant_id, # acting as user
                limit=5
            )
            log(f"Workflow Status: {final_state.status}")
            log(f"Workflow Results: {len(final_state.search_results)}")
            for r in final_state.search_results:
                 log(f" - {r.product.title} ({r.relevance_score})")
                 
        except Exception as e:
            log(f"Workflow failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
