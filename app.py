"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from routes.chat import router as chat_router
from routes.pages import router as pages_router
from routes.pages import STATIC_DIR
from routes.uploads import router as uploads_router
from routes.get_data import router as get_data_router
from config import CORS_ORIGINS

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(pages_router)
app.include_router(chat_router)
app.include_router(uploads_router)
app.include_router(get_data_router)
