"""Shared application services."""

import redis
from config import REDIS_DB, REDIS_HOST, REDIS_PORT
from qdrant_pdf_store import QdrantPdfStore


redis_client: redis.Redis | None = None

def get_redis_client():
    global redis_client
    if redis_client is None:
        redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            decode_responses=True,
        )
    return redis_client


qdrant_store:QdrantPdfStore | None = None

def get_qdrant_store():
    global qdrant_store
    if qdrant_store is None:
        qdrant_store = QdrantPdfStore()
    return qdrant_store