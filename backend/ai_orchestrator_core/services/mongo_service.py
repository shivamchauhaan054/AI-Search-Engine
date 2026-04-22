"""
MongoDB Service (Motor) - shared client.

Many routes currently create a new AsyncIOMotorClient per request. For analytics
events (high-write), we want a single shared client instance.
"""

from __future__ import annotations

from functools import lru_cache

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from ai_orchestrator_core.config.settings import get_settings


@lru_cache
def get_mongo_client() -> AsyncIOMotorClient:
    settings = get_settings()
    return AsyncIOMotorClient(settings.mongodb_uri)


def get_mongo_db() -> AsyncIOMotorDatabase:
    settings = get_settings()
    client = get_mongo_client()
    return client[settings.mongodb_database]


