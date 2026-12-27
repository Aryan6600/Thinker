"""Chat inference routes."""

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
from redisvl.query.filter import Tag
from redis import Redis
from . import store, llmCache
from .stream_response import stream_response
import requests
from services import redis_client
from config import (
    INFERENCE_CONNECT_TIMEOUT,
    INFERENCE_MODEL,
    INFERENCE_READ_TIMEOUT,
    INFERENCE_REASONING_EFFORT,
    INFERENCE_URL,
)


router = APIRouter()
MODEL = INFERENCE_MODEL


class UserQuery(BaseModel):
    """A chat request body."""

    query: str
    notebook_id: str



@router.post("/query")
def query(request: UserQuery):
    """Stream an inference response for a user query."""
    notebook_id = request.notebook_id
    query = request.query
    notebook_filter = Tag("notebook_id") == notebook_id
    stored_messages = redis_client.get(f"chat_history:{notebook_id}")
    messages = json.loads(stored_messages) if stored_messages else []
    context = messages.copy()
    qdrant_results = """"""
    try:
        cached_response= llmCache.check(
            prompt=query,
            return_fields=["prompt","response","metadata"],
            filter_expression=notebook_filter
            )
    except:
        raise HTTPException()

    if not cached_response:
        try: context_list = store.query_store(notebook_id,query)
        except:
            context_list = []
            qdrant_results +="Error: Can't query Qdrant Store for Context, response will be inaccurate"
        # print(context_list)

        for i in context_list:
            qdrant_results += i['payload']['text']

        print("Context: ", qdrant_results)

        context.append({"role": "user", "content": qdrant_results})

    context.append({"role": "user", "content": query})
    messages.append({"role": "user", "content": query})
    redis_client.set(f"chat_history:{notebook_id}", json.dumps(messages))

    request_params = {
        "model": MODEL,
        "messages": context,
        "reasoning_effort": INFERENCE_REASONING_EFFORT,
        "stream": True,
    }
    response=None
    if not cached_response:
        try:
            response = requests.post(
                INFERENCE_URL,
                json=request_params,
                timeout=(INFERENCE_CONNECT_TIMEOUT, INFERENCE_READ_TIMEOUT),
                stream=True,
            )
            response.raise_for_status()
            response.encoding = "utf-8"
        except requests.RequestException as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Inference failed for query {query}: {exc}",
            )


    return StreamingResponse(
        stream_response(response, messages, notebook_id, query, cached_response),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
