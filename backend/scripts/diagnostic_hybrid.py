import asyncio
import os
import sys

# Add project root to path
sys.path.append(os.getcwd())

from ai_orchestrator_core.services.hybrid_recommendation_service import get_hybrid_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

async def run_diagnostic():
    print("--- Starting Diagnostic ---")
    service = get_hybrid_service()
    
    print("Loading models...")
    try:
        await service.load_models()
        print("Models loaded.")
    except Exception as e:
        print(f"FAILED to load models: {e}")
        return

    query = "men shoes"
    print(f"Testing search for: '{query}'")
    try:
        results = await service.search(query, top_k=5)
        print(f"Found {len(results)} results.")
        for r in results:
            print(f" - {r['title']} (Score: {r['score']})")
    except Exception as e:
        print(f"Search failed: {e}")

    print("--- Diagnostic Complete ---")

if __name__ == "__main__":
    asyncio.run(run_diagnostic())
