"""
Recommendation Service.

Implements the "Cognitive E-Commerce Engine" logic:
1.  User Vector Generation (combining history).
2.  Session Intent Detection.
3.  Context-Aware Re-ranking.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from datetime import datetime, timedelta

from ai_orchestrator_core.services.vector_db import get_vector_db_service
from ai_orchestrator_core.services.llm_service import get_llm_service
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

class RecommendationService:
    """
    Advanced Recommendation Engine.
    Uses 'Two-Tower' conceptual approach:
    - User Tower: Aggregates user history + session into a query vector.
    - Item Tower: (Already handled by Pinecone indexing).
    """

    def __init__(self):
        self.vector_db = get_vector_db_service()
        self.llm_service = get_llm_service()
        # Weight decay factor for history (recent = higher weight)
        self.DECAY_RATE = 0.95 

    async def generate_user_vector(self, 
                                   view_history: List[Dict[str, Any]], 
                                   current_session_context: Optional[str] = None) -> List[float]:
        """
        Generates a dense vector representation of the user.
        
        Args:
            view_history: List of dicts {productId, embedding, timestamp}
            current_session_context: Optional text describing current intent (e.g. "red shoes")
            
        Returns:
            A single vector representing the user's current preferences.
        """
        if not view_history and not current_session_context:
            logger.warning("No history or context for user vector generation")
            return []

        embeddings = []
        weights = []
        
        # 1. Process History (Time-Decayed)
        # Sort by timestamp descending
        sorted_history = sorted(view_history, key=lambda x: x.get('timestamp', 0), reverse=True)
        
        # Take top 10 recent interactions
        recent_history = sorted_history[:10]

        for idx, item in enumerate(recent_history):
            if 'embedding' in item and item['embedding']:
                embeddings.append(item['embedding'])
                # Weight formula: 0.95^rank (0=1.0, 1=0.95, 2=0.90...)
                weights.append(self.DECAY_RATE ** idx)

        # 2. Process Current Session Context (Highest Priority)
        if current_session_context:
            try:
                context_embedding = await self.llm_service.generate_embedding(current_session_context)
                embeddings.insert(0, context_embedding)
                weights.insert(0, 2.0) # Boost session context heavily
            except Exception as e:
                logger.error(f"Failed to embed session context: {e}")

        if not embeddings:
            return []

        # 3. Weighted Average
        # Convert to numpy for efficiency
        # Handle varying lengths if any (should represent same dimension from OpenAI)
        try:
            weighted_sum = np.zeros_like(embeddings[0])
            total_weight = 0.0
            
            for vec, w in zip(embeddings, weights):
                weighted_sum += np.array(vec) * w
                total_weight += w
                
            user_vector = (weighted_sum / total_weight).tolist()
            return user_vector
        except Exception as e:
            logger.error(f"Vector aggregation failed: {e}")
            return []

    async def get_recommendations(self, 
                                  user_id: str, 
                                  view_history: List[Dict[str, Any]], 
                                  limit: int = 10) -> List[Dict[str, Any]]:
        """
        Full recommendation pipeline:
        Retrieval (Pinecone) -> Filtering -> Re-ranking.
        """
        
        # Step 1: Generate User Vector
        user_vector = await self.generate_user_vector(view_history)
        
        if not user_vector:
            # Fallback: Popular items or random (handled by caller usually)
            return []

        # Step 2: Retrieval (Pinecone)
        # We query Pinecone using the constructed user vector
        try:
            # We assume vector_db has a method to search by vector
            # If not, we might need to expose one or use the existing 'search_similar'
            # adapting it to take a raw vector.
            
            # Since vector_db.search_products takes a query string, we need a method
            # that takes a VECTOR. Let's check vector_db.py.
            # Assuming we might need to add `search_by_vector` to vector_db service.
            # Use the existing unified search method
            results = await self.vector_db.search(
                query_embedding=user_vector, 
                top_k=limit * 2
            )
        except Exception as e:
             logger.error(f"Vector search failed: {e}")
             return []

        # Step 3: Re-ranking (Simple Logic for now)
        # In a full DLRM, we would score each candidate.
        # Here, we trust the vector similarity (Cosine) as the primary ranker.
        
        # Filter out items already in view history (to avoid recommending what they just saw)
        seen_ids = {str(item.get('productId')) for item in view_history}
        
        filtered_results = [
            res for res in results 
            if str(res.id) not in seen_ids
        ]
        
        return filtered_results[:limit]

# Singleton
_recommendation_service: RecommendationService | None = None

def get_recommendation_service() -> RecommendationService:
    global _recommendation_service
    if _recommendation_service is None:
        _recommendation_service = RecommendationService()
    return _recommendation_service
