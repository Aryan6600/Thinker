"""Application route modules."""
from qdrant_pdf_store import QdrantPdfStore
from pathlib import Path
import sqlite3
store = QdrantPdfStore()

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