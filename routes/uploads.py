"""File upload routes."""

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pathlib import Path
import mimetypes
import sqlite3
import uuid
from . import store
from . import PROJECT_DIR
from .import UPLOAD_DB
from . import UPLOAD_DIR
from pydantic import BaseModel

router = APIRouter()

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    notebook_id: str = Form(...),
):
    """Store an uploaded PDF on disk, record it, and index it in Qdrant."""
    original_filename = Path((file.filename or "").replace("\\", "/")).name
    if not original_filename:
        
        raise HTTPException(status_code=400, detail="A filename is required.")

    extension = Path(original_filename).suffix.lower()
    media_type = file.content_type or mimetypes.guess_type(original_filename)[0] or "application/octet-stream"
    if extension != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are accepted.",
        )

    upload_id = str(uuid.uuid4())
    upload_folder = UPLOAD_DIR / notebook_id / upload_id
    print("Works till here 1")
    upload_folder.mkdir(parents=True, exist_ok=True)
    stored_file = upload_folder / original_filename

    size = 0
    try:
        with stored_file.open("wb") as output:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                size += len(chunk)

        with sqlite3.connect(UPLOAD_DB) as connection:
            connection.execute(
                """
                INSERT INTO uploads (id, notebook_id, filename, size, type, stored_path)
                VALUES (?, ?, ?, ?, ?,?)
                """,
                (upload_id,notebook_id, original_filename, size, media_type, str(stored_file)),
            )
    except Exception:
        stored_file.unlink(missing_ok=True)
        if upload_folder.exists():
            upload_folder.rmdir()
        raise

    try:
        indexed_chunk_count = store.store_pdf(stored_file,notebook_id)
    except Exception as exc:
        with sqlite3.connect(UPLOAD_DB) as connection:
            connection.execute("DELETE FROM uploads WHERE id = ?", (upload_id,))
        stored_file.unlink(missing_ok=True)
        if upload_folder.exists():
            upload_folder.rmdir()
        raise HTTPException(
            status_code=500,
            detail=f"PDF could not be indexed in Qdrant: {exc}",
        ) from exc

    return {
        "id": upload_id,
        "filename": original_filename,
        "size": size,
        "type": media_type,
        "indexed_chunk_count": indexed_chunk_count,
    }
