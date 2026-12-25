"""Page and static-serving routes."""

from fastapi import APIRouter
from fastapi.responses import FileResponse
from pathlib import Path

router = APIRouter()
PROJECT_DIR = Path(__file__).parent.parent
STATIC_DIR = PROJECT_DIR / "static"


@router.get("/")
def chat_page():
    """Serve the chat page."""
    return FileResponse(STATIC_DIR / "index.html")
