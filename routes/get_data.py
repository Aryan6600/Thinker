from fastapi import APIRouter, Query
from pydantic import BaseModel
import sqlite3
import json
import uuid
from .import UPLOAD_DB

from services import get_redis_client

router = APIRouter()

class NotebookIdRequest(BaseModel):
    notebook_id: str
class TitleChangeReq(BaseModel):
    notebook_id: str
    new_title: str

@router.get('/uploaded_files')
def get_files(notebook_id: str = Query(...)):
    with sqlite3.connect(UPLOAD_DB) as conn:
        conn.row_factory = sqlite3.Row
        data = conn.execute(
            """
            SELECT id, filename, size, type, stored_path, notebook_id, created_at
            FROM uploads
            WHERE notebook_id=?
            ORDER BY created_at DESC
            """,
            (notebook_id,),
        )
        return [dict(row) for row in data.fetchall()]


@router.get('/chat_history')
def get_chat_history(notebook_id: str = Query(...)):
    redis_client = get_redis_client()
    chat = redis_client.get(f"chat_history:{notebook_id}")
    if not chat:
        return []

    return json.loads(chat)

## TO handle exceptions
@router.get('/notebooks/all')
def get_all_notebooks():
    with sqlite3.connect(UPLOAD_DB) as connection:
        data = connection.execute("SELECT * from notebooks;")
        notebooks = data.fetchall()
        return notebooks


@router.get('/notebooks/new')
def create_new_notebook():
    with sqlite3.connect(UPLOAD_DB) as connection:
        new_id = str(uuid.uuid4())

        data = connection.execute("INSERT into notebooks(id, name) values(?,?);",(new_id,"Untilted."))
   
        return {"id":new_id}

@router.post('/notebooks/update/title')
def create_new_notebook(req:TitleChangeReq):
    new_title = req.new_title
    notebook_id = req.notebook_id

    with sqlite3.connect(UPLOAD_DB) as connection:

        data = connection.execute("UPDATE notebooks SET name=? WHERE id=?",(new_title ,notebook_id))

    return new_title