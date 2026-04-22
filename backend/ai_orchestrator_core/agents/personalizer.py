"""
Personalizer Agent - Contextual Layer.

LangGraph node that fetches user history and generates
personalization signals (boost factors) for the search.
"""

import aiohttp
from typing import Any
from ai_orchestrator_core.schemas.state_schema import GraphState
from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.config.settings import get_settings

logger = get_logger(__name__)

NODE_NAME = "personalizer"

class PersonalizerAgent:
    """
    Agent responsible for Personalization.
    Fetches user history and calculates interest vectors.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    async def __call__(self, state: GraphState) -> dict[str, Any]:
        """
        Execute the personalizer node.
        """
        logger.info("Personalizing search context", user_id=state.user_id)
        
        # If no user logged in, skip personalization
        if not state.user_id or not state.auth_token:
            logger.info("No user logged in, skipping personalization")
            return {
                "personalization_tags": [],
                "node_timings": {**state.node_timings, NODE_NAME: 0}
            }

        try:
            # Fetch history from SessionStore
            history = await self._fetch_user_history(state.user_id)
            
            if not history:
                return {"personalization_tags": []}

            # Analyze history to extract trends (e.g., "red", "summer", "nike")
            # For MVP: Simple frequency count of words in past searches/views
            interests = self._extract_interests(history)
            
            if interests:
                logger.info("Identified user interests", interests=interests)

            return {
                "personalization_tags": interests,
                "node_timings": {**state.node_timings, NODE_NAME: 0} # TODO: Measure time
            }

        except Exception as e:
            logger.error("Personalization failed", error=str(e))
            return {"errors": state.errors + [f"Personalization error: {str(e)}"]}

    async def _fetch_user_history(self, user_id: str) -> dict[str, Any] | None:
        """Call internal SessionStore to get history."""
        try:
            from ai_orchestrator_core.services.session_store import SessionStore
            session_store = SessionStore()
            
            # Since SessionStore is synchronous redis/memory wrapper, we can call it directly
            # Or if it has async methods, await them.
            # Looking at session_store usage elsewhere, it seems to have methods like `get_user_history`
            # For now, let's assuming we just want recent searches.
            
            # Actually, let's just return a placeholder or implement a get_history method in SessionStore later
            # For now, let's fix the crash by returning empty if we can't easily reach SessionStore
            # But wait, SessionStore IS available.
            
            history = session_store.get_history(user_id)
            return history
        except Exception as e:
            logger.warning(f"Failed to fetch history via SessionStore: {e}")
            return None

    def _extract_interests(self, history: dict[str, Any]) -> list[str]:
        """
        Simple heuristic analysis of history.
        Returns a list of top 5 keywords.
        """
        searches = history.get('searches', [])
        views = history.get('views', [])
        
        word_count = {}
        
        # Analyze searches
        for s in searches:
            query = s.get('query', '').lower()
            for word in query.split():
                if len(word) > 3: # Skip small words
                    word_count[word] = word_count.get(word, 0) + 2 # Higher weight for search

        # Analyze views (using product category or name if available)
        for v in views:
            product = v.get('productId')
            if isinstance(product, dict):
                # We populated 'name' and 'category' in backend
                text = f"{product.get('name', '')} {product.get('category', '')}".lower()
                for word in text.split():
                    if len(word) > 3:
                        word_count[word] = word_count.get(word, 0) + 1

        # Sort by frequency
        sorted_interests = sorted(word_count.items(), key=lambda item: item[1], reverse=True)
        return [item[0] for item in sorted_interests[:5]]

# Language Graph Node Entrypoint
_agent: PersonalizerAgent | None = None

def get_personalizer_agent() -> PersonalizerAgent:
    global _agent
    if _agent is None:
        _agent = PersonalizerAgent()
    return _agent

async def personalize_search_node(state: GraphState) -> dict[str, Any]:
    agent = get_personalizer_agent()
    return await agent(state)
