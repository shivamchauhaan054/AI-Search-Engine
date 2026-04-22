"""
Hybrid Recommendation Service.

Integrates local models (FAISS, BM25, SBERT) for high-performance, private recommendations.
"""

import os
import json
import pickle
import re
import asyncio
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd

# Third-party imports
try:
    import faiss
    from sentence_transformers import SentenceTransformer
    from rank_bm25 import BM25Okapi
except ImportError:
    # Handle missing deps gracefully during startup/linting
    faiss = None
    SentenceTransformer = None
    BM25Okapi = None

from ai_orchestrator_core.utils.logger import get_logger
from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.services.cache_service import get_cache_service

logger = get_logger(__name__)

class HybridRecommendationService:
    """
    Service for local hybrid product recommendations.
    Combines:
    1. Keyword Search (BM25)
    2. Semantic Search (SBERT + FAISS)
    """

    def __init__(self):
        self.settings = get_settings()
        # Assume models are in AI-Driven-Shopping-Engine/models
        # We need to resolve the absolute path relative to CWD or configured path
        base_dir = os.getcwd() # Should be AI-Driven-Shopping-Engine root
        self.model_dir = os.path.join(base_dir, "models")
        
        self.products_df = None
        self.bm25 = None
        self.sbert_model = None
        self.embeddings = None
        self.faiss_index = None
        
        # Collaborative Models
        self.user_factors = None
        self.item_factors = None
        self.user_map = {} # External ID to Internal Index
        
        self.cache_service = get_cache_service()
        self.is_ready = False

    async def load_models(self):
        """
        Asynchronously load heavy models into memory.
        """
        if self.is_ready:
            return

        logger.info("🔄 Loading hybrid recommendation models...")

        try:
            # We wrap blocking IO in thread executor
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._load_models_sync)
            self.is_ready = True
            logger.info("✅ Hybrid models loaded successfully")
        except Exception as e:
            logger.error(f"❌ Failed to load hybrid models: {e}")
            # Non-fatal error? Should we crash? 
            # For now, just log, and methods will fail gracefully.

    def _load_models_sync(self):
        """Synchronous model loading logic."""
        if not SentenceTransformer or not faiss:
            raise ImportError("Required libraries (sentence-transformers, faiss) not installed.")

        content_based_dir = os.path.join(self.model_dir, "content_based")
        
        # 1. Load Product Metadata
        meta_path = os.path.join(content_based_dir, "products_metadata.pkl")
        if not os.path.exists(meta_path):
             raise FileNotFoundError(f"Metadata not found at {meta_path}")
        self.products_df = pd.read_pickle(meta_path)
        
        # 2. Load BM25
        bm25_path = os.path.join(content_based_dir, "bm25_model.pkl")
        with open(bm25_path, 'rb') as f:
            self.bm25 = pickle.load(f)

        # 3. Load SBERT
        config_path = os.path.join(content_based_dir, "config.json")
        with open(config_path, 'r') as f:
            config = json.load(f)
        self.sbert_model = SentenceTransformer(config['sbert_model_name'])

        # 4. Load Embeddings & FAISS
        emb_path = os.path.join(content_based_dir, "sbert_embeddings.npy")
        self.embeddings = np.load(emb_path)
        
        index_path = os.path.join(content_based_dir, "faiss_index.bin")
        self.faiss_index = faiss.read_index(index_path)

        # 5. Load Collaborative Filtering (ALS)
        try:
             self._load_collaborative_model_sync()
        except Exception as e:
             logger.warning(f"Collaborative specific models failed to load (skipping CF): {e}")

    def _load_collaborative_model_sync(self):
        """Load Spark ALS matrix factorization models from Parquet."""
        als_path = os.path.join(self.model_dir, "collaborative", "als_model")
        if not os.path.exists(als_path):
            return

        # Load Item Factors
        item_path = os.path.join(als_path, "itemFactors")
        if os.path.exists(item_path):
            # Read all parquet parts
            # Spark writes partition files like part-00000...
            # Pandas read_parquet accepts a directory if pyarrow/fastparquet installed.
            # Fallback: glob files
            import glob
            files = glob.glob(os.path.join(item_path, "*.parquet"))
            dfs = [pd.read_parquet(f) for f in files]
            if dfs:
                items_df = pd.concat(dfs)
                # itemFactors schema: id (int), features (array<float>)
                # We need to stack features into a matrix
                # Sort by ID for easier mapping if indices match
                items_df = items_df.sort_values("id")
                # Convert list of features to numpy matrix
                self.item_factors = np.vstack(items_df['features'].values)
                self.item_ids = items_df['id'].values # Internal IDs

        # Load User Factors
        user_path = os.path.join(als_path, "userFactors")
        if os.path.exists(user_path):
             files = glob.glob(os.path.join(user_path, "*.parquet"))
             dfs = [pd.read_parquet(f) for f in files]
             if dfs:
                 users_df = pd.concat(dfs)
                 # Map string user_id (if external) or verify schema.
                 # Spark ALS usually uses int IDs. We need the mapping from 'user_labels.csv' usually.
                 # For now, let's load the matrix first.
                 self.user_factors = np.vstack(users_df['features'].values)
                 self.user_ids = users_df['id'].values # Internal IDs
        
        # Load Labels for mapping (External <-> Internal)
        # Assuming user_labels.csv maps internal_id, external_id
        collab_dir = os.path.join(self.model_dir, "collaborative")
        user_labels_path = os.path.join(collab_dir, "user_labels.csv")
        if os.path.exists(user_labels_path):
             # Just basic CSV read
             # user_labels might be huge, loading into dict might be memory intensive.
             # Optimized: Load on demand or keep in DF? For 100k users, dict is fine (~10MB).
             labels_df = pd.read_csv(user_labels_path)
             # Expected columns: user_id (external), user_index (internal) or similar
             # If columns not known, we guess or check tasks.
             # Let's assume standard 'user_id', 'user_index'
             if 'user_id' in labels_df.columns and 'user_index' in labels_df.columns:
                 self.user_map = pd.Series(labels_df.user_index.values, index=labels_df.user_id).to_dict()

        logger.info("Collaborative models loaded.")

    def _normalize(self, scores: np.ndarray) -> np.ndarray:
        """Min-max normalization helper."""
        if len(scores) == 0:
            return scores
        min_s, max_s = scores.min(), scores.max()
        if max_s - min_s == 0:
            return np.zeros_like(scores)
        return (scores - min_s) / (max_s - min_s)

    async def search(self, query: str, top_k: int = 10, alpha: float = 0.5) -> List[Dict[str, Any]]:
        """
        Hybrid search for products.
        """
        if not self.is_ready:
            logger.warning("Hybrid engine not ready, returning empty")
            return []

        # Run CPU-intensive search in thread
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(None, lambda: self._search_sync(query, top_k, alpha))
        return results

    def _search_sync(self, query: str, top_k: int, alpha: float) -> List[Dict[str, Any]]:
        """Sync implementation of search."""
        # BM25
        query_tokens = re.sub(r"[^a-z0-9\s]", " ", query.lower()).split()
        bm25_scores = self.bm25.get_scores(query_tokens)
        bm25_norm = self._normalize(bm25_scores)

        # SBERT
        query_vec = self.sbert_model.encode([query]).astype('float32')
        faiss.normalize_L2(query_vec)
        distances, indices = self.faiss_index.search(query_vec, len(self.products_df))
        
        # Map FAISS results to full array for fusion
        # Note: This might be slow for huge catalogs (1M+), ok for 100k
        sbert_scores = np.zeros(len(self.products_df))
        sbert_scores[indices[0]] = distances[0]
        sbert_norm = self._normalize(sbert_scores)

        # Fusion
        final_scores = alpha * bm25_norm + (1 - alpha) * sbert_norm

        # Top-K
        top_indices = np.argsort(final_scores)[::-1][:top_k]
        
        # Format results
        results = []
        for idx in top_indices:
            row = self.products_df.iloc[idx]
            results.append({
                "id": str(row['article_id']), # Ensure string ID for consistency
                "title": row['prod_name'],
                "description": f"{row['product_type_name']} - {row['colour_group_name']}",
                "price": 0.0, # Placeholder if not in metadata, or fetch from DB
                "category": row['product_type_name'],
                "score": float(final_scores[idx]),
                # Default image if not in df
                "image_url": None 
            })
            
        return results

    async def recommend_for_user(self, user_id: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Get User-to-Item recommendations using Collaborative Filtering (ALS).
        """
        if not self.is_ready:
            return []

        # Check Cache
        cached = await self.cache_service.get(f"rec:{user_id}")
        if cached:
            return cached

        # Run Sync Logic
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(None, lambda: self._recommend_sync(user_id, top_k))
        
        if results:
            await self.cache_service.set(f"rec:{user_id}", results, ttl_seconds=3600)
            
        return results

    def _recommend_sync(self, user_id: str, top_k: int) -> List[Dict[str, Any]]:
        if self.user_factors is None or self.item_factors is None:
            return []

        # 1. Map External User ID -> Internal Index
        # Fallback: if user_map not loaded, we can't recommend for specific user ID unless it's the internal int
        internal_id = self.user_map.get(user_id)
        if internal_id is None:
            # Cold start user or mapping missing
            return []

        # 2. Get User Vector
        # We need to find the row in user_factors corresponding to this internal_id
        # self.user_ids stores the ID for each row in self.user_factors
        # Ideally user_ids is sorted and sequential, effectively the index.
        # Search for the index where self.user_ids == internal_id
        # Optimization: use dictionary/hash map for ID -> Row Index if not sequential
        # For prototype, assume we can find it:
        
        row_idx_search = np.where(self.user_ids == internal_id)[0]
        if len(row_idx_search) == 0:
            return []
        
        row_idx = row_idx_search[0]
        user_vec = self.user_factors[row_idx] # Shape (features,)

        # 3. Compute Scores = user_vec . item_maxtrix.T
        # item_factors: (n_items, features)
        scores = self.item_factors.dot(user_vec)

        # 4. Top K
        # argpartition is faster than sort for finding top k
        top_indices = np.argpartition(scores, -top_k)[-top_k:]
        # sorting these top k
        top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]

        results = []
        for idx in top_indices:
            internal_item_id = self.item_ids[idx]
            score = float(scores[idx])
            
            # Map Internal Item ID -> External Product Metadata
            # self.products_df usually keyed by 'article_id' (external)
            # We need valid link. Assuming internal_item_id roughly matches or using mapping?
            # Issue: 'item_labels.csv' would map internal->external. 
            # Fallback: Check if internal_item_id exists as article_id
            
            matches = self.products_df[self.products_df['article_id'].astype(str) == str(internal_item_id)]
            if len(matches) > 0:
                row = matches.iloc[0]
                results.append({
                    "id": str(row['article_id']),
                    "title": row['prod_name'],
                    "description": row['product_type_name'],
                    "price": 0.0,
                    "category": row['product_type_name'],
                    "score": score,
                    "image_url": None,
                    "source": "collaborative" 
                })
        
        return results

    async def get_similar_products(self, product_id: str, top_k: int = 6) -> List[Dict[str, Any]]:
        """
        Get Item-to-Item recommendations.
        """
        if not self.is_ready:
            return []

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: self._get_similar_sync(product_id, top_k))

    def _get_similar_sync(self, article_id: str, top_k: int) -> List[Dict[str, Any]]:
        try:
            # article_id might be string in DB but int in DF, handle conversion
            # self.products_df['article_id'] assumed to be string-like or compatible
            
            # Find index
            # Ensure type compatibility
            matches = self.products_df[self.products_df['article_id'].astype(str) == str(article_id)]
            if len(matches) == 0:
                logger.warning(f"Product {article_id} not found in local model registry")
                return []
            
            idx = matches.index[0]

            # Search FAISS
            query_vec = self.embeddings[idx].reshape(1, -1).astype('float32')
            faiss.normalize_L2(query_vec)
            distances, indices = self.faiss_index.search(query_vec, top_k + 1)

            # Map results
            results = []
            # indices[0][0] is the item itself usually
            for i, result_idx in enumerate(indices[0]):
                if result_idx == idx:
                    continue # Skip self
                
                row = self.products_df.iloc[result_idx]
                results.append({
                     "id": str(row['article_id']),
                     "title": row['prod_name'],
                     "description": f"{row['product_type_name']}",
                     "price": 0.0,
                     "category": row['product_type_name'],
                     "score": float(distances[0][i])
                })
                if len(results) >= top_k:
                    break

            return results
        except Exception as e:
            logger.error(f"Error in similar products: {e}")
            return []

# Singleton
_hybrid_service: Optional[HybridRecommendationService] = None

def get_hybrid_service() -> HybridRecommendationService:
    global _hybrid_service
    if _hybrid_service is None:
        _hybrid_service = HybridRecommendationService()
    return _hybrid_service
