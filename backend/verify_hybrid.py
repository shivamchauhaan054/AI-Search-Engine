import asyncio
import sys
import os

# Add project root to path
sys.path.append(os.getcwd())

from ai_orchestrator_core.services.hybrid_recommendation_service import HybridRecommendationService

async def main():
    print("🚀 Initializing Hybrid Service...")
    service = HybridRecommendationService()
    
    print("🔄 Loading models...")
    try:
        await service.load_models()
        print("✅ Models loaded!")
    except Exception as e:
        print(f"❌ Failed to load models: {e}")
        return

    print("\n🔎 Testing Search query='shoe'...")
    results = await service.search("shoe", top_k=3)
    for res in results:
        print(f" - {res['title']} (Score: {res['score']:.4f}) [ID: {res['id']}]")
    
    if results:
        test_id = results[0]['id']
        print(f"\n🔗 Testing Similar Products for ID: {test_id}...")
        similar = await service.get_similar_products(test_id, top_k=3)
        for res in similar:
             print(f" - {res['title']} (Score: {res['score']:.4f})")
    
    print("\n✨ Verification Complete")

if __name__ == "__main__":
    asyncio.run(main())
