from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class UserSession:
    views: List[Dict[str, Any]] = field(default_factory=list)
    searches: List[Dict[str, Any]] = field(default_factory=list)
    sync_status: str = "idle" # idle, indexing, completed, error
    sync_progress: int = 0

class SessionStore:
    _instance = None
    _store: Dict[str, UserSession] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SessionStore, cls).__new__(cls)
        return cls._instance

    def add_view(self, user_id: str, product_id: str, timestamp: float = 0):
        logger.info(f"SessionStore: Adding view for {user_id}: {product_id}")
        if user_id not in self._store:
            self._store[user_id] = UserSession()
        
        # Add view
        self._store[user_id].views.append({
            "productId": product_id,
            "timestamp": timestamp
        })
        # Keep last 20
        if len(self._store[user_id].views) > 20:
            self._store[user_id].views.pop(0)

    def add_search(self, user_id: str, query: str, timestamp: float = 0):
        logger.info(f"SessionStore: Adding search for {user_id}: {query}")
        if user_id not in self._store:
            self._store[user_id] = UserSession()
        
        # Add search
        self._store[user_id].searches.append({
            "query": query,
            "timestamp": timestamp
        })
        # Keep last 20
        if len(self._store[user_id].searches) > 20:
            self._store[user_id].searches.pop(0)
            
    def set_sync_status(self, user_id: str, status: str, progress: int = 0):
        if user_id not in self._store:
            self._store[user_id] = UserSession()
        self._store[user_id].sync_status = status
        self._store[user_id].sync_progress = progress
        
    def get_sync_status(self, user_id: str) -> Dict[str, Any]:
        if user_id not in self._store:
            return {"status": "idle", "progress": 0}
        session = self._store[user_id]
        return {
            "status": session.sync_status,
            "progress": session.sync_progress
        }

    def get_history(self, user_id: str) -> Dict[str, Any]:
        """Returns full session history for personalization."""
        if user_id not in self._store:
            return {"searches": [], "views": []}
        session = self._store[user_id]
        return {
            "searches": session.searches,
            "views": session.views
        }

    def get_session(self, user_id: str) -> Optional[UserSession]:
        return self._store.get(user_id)

    def get_last_interaction(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Returns the most recent view or search."""
        session = self.get_session(user_id)
        if not session:
            return None
        
        last_view = session.views[-1] if session.views else None
        last_search = session.searches[-1] if session.searches else None
        
        if not last_view and not last_search:
            return None
        
        if last_view and not last_search:
            return {"type": "view", "data": last_view}
            
        if last_search and not last_view:
            return {"type": "search", "data": last_search}
            
        # Compare timestamps if both exist
        # Assuming timestamps are floats/ints
        if (last_view.get("timestamp", 0) or 0) >= (last_search.get("timestamp", 0) or 0):
             return {"type": "view", "data": last_view}
        else:
             return {"type": "search", "data": last_search}

def get_session_store() -> SessionStore:
    return SessionStore()
