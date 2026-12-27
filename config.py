"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def env(name: str, default: str) -> str:
    return os.getenv(name, default)


REDIS_HOST = env("REDIS_HOST", "localhost")
REDIS_PORT = int(env("REDIS_PORT", "6379"))
REDIS_DB = int(env("REDIS_DB", "0"))

INFERENCE_URL = env(
    "INFERENCE_URL",
    "http://127.0.0.1:10100/inference/v1/chat/completions",
)
INFERENCE_MODEL = env(
    "INFERENCE_MODEL",
    "hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf",
)
INFERENCE_CONNECT_TIMEOUT = float(env("INFERENCE_CONNECT_TIMEOUT", "10"))
INFERENCE_READ_TIMEOUT = float(env("INFERENCE_READ_TIMEOUT", "120"))
INFERENCE_REASONING_EFFORT = env("INFERENCE_REASONING_EFFORT", "none")

QDRANT_HOST = env("QDRANT_HOST", "localhost")
QDRANT_PORT = int(env("QDRANT_PORT", "6333"))
QDRANT_COLLECTION = env("QDRANT_COLLECTION", "pdf_documents")
QDRANT_EMBEDDING_MODEL = env(
    "QDRANT_EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5",
)
QDRANT_CHUNK_SIZE = int(env("QDRANT_CHUNK_SIZE", "1000"))
QDRANT_CHUNK_OVERLAP = int(env("QDRANT_CHUNK_OVERLAP", "200"))

CACHE_NAME = env("CACHE_NAME", "llmcache")
CACHE_DISTANCE_THRESHOLD = float(env("CACHE_DISTANCE_THRESHOLD", "0.3"))
CACHE_TTL = int(env("CACHE_TTL", "300"))
CACHE_EMBEDDING_MODEL = env(
    "CACHE_EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5",
)

CORS_ORIGINS = [
    origin.strip()
    for origin in env(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
