"""Application route modules."""
from qdrant_pdf_store import QdrantPdfStore
from pathlib import Path
import sqlite3
from config import (
    QDRANT_CHUNK_OVERLAP,
    QDRANT_CHUNK_SIZE,
    QDRANT_COLLECTION,
    QDRANT_EMBEDDING_MODEL,
    QDRANT_HOST,
    QDRANT_PORT,
)

store = QdrantPdfStore(
    host=QDRANT_HOST,
    port=QDRANT_PORT,
    collection_name=QDRANT_COLLECTION,
    embedding_model=QDRANT_EMBEDDING_MODEL,
    chunk_size=QDRANT_CHUNK_SIZE,
    chunk_overlap=QDRANT_CHUNK_OVERLAP,
)

PROJECT_DIR = Path(__file__).parent.parent
UPLOAD_DIR = PROJECT_DIR / "uploads"
UPLOAD_DB = PROJECT_DIR / "uploads.db"
UPLOAD_DIR.mkdir(exist_ok=True)

def init_database():
    """Create the upload table when the app starts."""
    with sqlite3.connect(UPLOAD_DB) as connection:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS notebooks (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS uploads (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                size INTEGER NOT NULL,
                type TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                notebook_id TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(notebook_id) REFERENCES notebook(id)
            );
            """
        )



init_database()

from redisvl.extensions.cache.llm import SemanticCache
from redisvl.utils.vectorize.custom import CustomVectorizer
from fastembed import TextEmbedding
from services import redis_client
from config import (
    CACHE_DISTANCE_THRESHOLD,
    CACHE_EMBEDDING_MODEL,
    CACHE_NAME,
    CACHE_TTL,
)

embedding_model = TextEmbedding(model_name=CACHE_EMBEDDING_MODEL)

def embed_text(text: str) -> list[float]:
    vector = next(embedding_model.embed([text]))
    return [float(value) for value in vector]

def embed_texts(texts: list[str]) -> list[list[float]]:
    return [
        [float(value) for value in vector]
        for vector in embedding_model.embed(texts)
    ]

cache_vectorizer = CustomVectorizer(
    embed=embed_text,
    embed_many=embed_texts,
)

llmCache = SemanticCache(
    name=CACHE_NAME,
    distance_threshold=CACHE_DISTANCE_THRESHOLD,
    ttl=CACHE_TTL,
    redis_client=redis_client,
    vectorizer=cache_vectorizer,
    filterable_fields=[
        {"name": "notebook_id", "type": "tag"}
    ]
)
