"""PDF indexing and search using Qdrant and FastEmbed."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastembed import TextEmbedding
from pypdf import PdfReader
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.models import Filter, FieldCondition, MatchValue
from config import (
    QDRANT_CHUNK_OVERLAP,
    QDRANT_CHUNK_SIZE,
    QDRANT_COLLECTION,
    QDRANT_EMBEDDING_MODEL,
    QDRANT_HOST,
    QDRANT_PORT,
)



class QdrantPdfStore:
    """Parse PDFs, embed their text, and store/query chunks in Qdrant."""

    def __init__(
        self,
        host: str = QDRANT_HOST,
        port: int = QDRANT_PORT,
        collection_name: str = QDRANT_COLLECTION,
        embedding_model: str = QDRANT_EMBEDDING_MODEL,
        chunk_size: int = QDRANT_CHUNK_SIZE,
        chunk_overlap: int = QDRANT_CHUNK_OVERLAP,
    ) -> None:
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")

        self.collection_name = collection_name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.embedding_model = TextEmbedding(model_name=embedding_model)
        self.client = QdrantClient(host=host, port=port)
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        collections = self.client.get_collections().collections
        if any(collection.name == self.collection_name for collection in collections):
            return

        dimension = len(next(iter(self.embedding_model.embed(["dimension probe"]))))
        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=models.VectorParams(
                size=dimension,
                distance=models.Distance.COSINE,
            ),
        )

    @staticmethod
    def _chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
        text = " ".join(text.split())
        if not text:
            return []

        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end == len(text):
                break
            start = end - overlap
        return chunks

    def parse_pdf(self, pdf_path: str | os.PathLike[str]) -> list[dict[str, Any]]:
        """Return page text and PDF metadata ready for chunking."""
        path = Path(pdf_path)
        if not path.is_file():
            raise FileNotFoundError(path)

        reader = PdfReader(str(path))
        pages = []
        pdf_metadata = reader.metadata
        general_details = {
            "source_path": str(path.resolve()),
            "file_size_bytes": path.stat().st_size,
            "total_pages": len(reader.pages),
            "pdf_title": getattr(pdf_metadata, "title", None) if pdf_metadata else None,
            "pdf_author": getattr(pdf_metadata, "author", None) if pdf_metadata else None,
        }
        for page_num, page in enumerate(reader.pages, start=1):
            pages.append(
                {
                    "page_num": page_num,
                    "text": page.extract_text() or "",
                    "file_name": path.name,
                    "general_details": general_details,
                }
            )
        return pages

    def store_pdf(self, pdf_path: str | os.PathLike[str],notebook_id: str) -> int:
        """Parse a PDF, embed its chunks, and upsert them into Qdrant."""
        pages = self.parse_pdf(pdf_path)
        date_chunked = datetime.now(timezone.utc).isoformat()
        pending_points: list[tuple[str, dict[str, Any]]] = []
        point_texts: list[str] = []

        for page in pages:
            for chunk_num, chunk_text in enumerate(
                self._chunks(page["text"], self.chunk_size, self.chunk_overlap),
                start=1,
            ):
                point_texts.append(chunk_text)
                payload = {
                    "text": chunk_text,
                    "page_num": page["page_num"],
                    "chunk_num": chunk_num,
                    "date_chunked": date_chunked,
                    "file_name": page["file_name"],
                    **page["general_details"],
                    "notebook_id":notebook_id
                }
                point_id = str(
                    uuid.uuid5(
                        uuid.NAMESPACE_URL,
                        f"{page['file_name']}:{page['page_num']}:{chunk_num}:{chunk_text}",
                    )
                )
                pending_points.append((point_id, payload))

        if not pending_points:
            return 0

        vectors = [vector.tolist() for vector in self.embedding_model.embed(point_texts)]
        points = [
            models.PointStruct(id=point_id, vector=vector, payload=payload)
            for (point_id, payload), vector in zip(pending_points, vectors)
        ]

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )
        return len(points)

    def query_store(self, notebook_id:str, query: str, limit: int = 3) -> list[dict[str, Any]]:
        """Return the top matching chunks for a text query."""
        if limit < 1:
            raise ValueError("limit must be at least 1")

        query_vector = next(self.embedding_model.embed([query])).tolist()
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=min(limit, 3),
            with_payload=True,
            query_filter=Filter(
                must=[
                    FieldCondition(
                        key="notebook_id",
                        match=MatchValue(value=notebook_id),
                    )
                ]
            ),
        )
        return [
            {
                "id": str(point.id),
                "score": point.score,
                "payload": point.payload,
            }
            for point in response.points
        ]
