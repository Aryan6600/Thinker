"""Chat inference routes."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
from . import store
import requests

from services import redis_client


router = APIRouter()
INFERENCE_URL = "http://127.0.0.1:10100/inference/v1/chat/completions"
MODEL = "hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf"


class UserQuery(BaseModel):
    """A chat request body."""

    query: str
    notebook_id: str


# @router.delete("/history")
# def clear_history():
#     """Clear stored conversation history."""
#     redis_client.delete("chat_history:test")
#     return {"status": "cleared"}


@router.post("/query")
def query(request: UserQuery):
    """Stream an inference response for a user query."""
    stored_messages = redis_client.get("chat_history:test")
    messages = json.loads(stored_messages) if stored_messages else []
    context = messages.copy()
    qdrant_results = """"""
    notebook_id = request.notebook_id
    query = request.query
    try:
        context_list = store.query_store(notebook_id,query)
    except:
        context_list = []
        qdrant_results +="Error: Can't query Qdrant Store for Context, response will be inaccurate"
    # print(context_list)
    for i in context_list:
        qdrant_results += i['payload']['text']
    print("Context: ", qdrant_results)
    context.append({"role": "user", "content": qdrant_results})
    messages.append({"role": "user", "content": query})
    redis_client.set(f"chat_history:{notebook_id}", json.dumps(messages))
    request_params = {
        "model": MODEL,
        "messages": context,
        "reasoning_effort": "none",
        "stream": True,
    }

    try:
        response = requests.post(
            INFERENCE_URL,
            json=request_params,
            timeout=(10, 120),
            stream=True,
        )
        response.raise_for_status()
        response.encoding = "utf-8"
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Inference failed for query {query}: {exc}",
        )

    def stream_response():
        assistant_content = []

        try:
            for line in response.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data:"):
                    continue

                data = line[5:].strip()
                if data == "[DONE]":
                    break

                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue

                if "error" in chunk:
                    yield "data: " + json.dumps({"error": chunk["error"]}) + "\n\n"
                    print(chunk)
                    return

                if "timings" in chunk:
                    print(chunk)
                    yield "data: " + json.dumps({"timings": chunk["timings"]}) + "\n\n"

                choices = chunk.get("choices", [])
                if not choices:
                    continue

                reasoning = choices[0].get("delta", {}).get("reasoning_content")
                if reasoning:
                    yield "data: " + json.dumps({"reasoning_content": reasoning}) + "\n\n"

                content = choices[0].get("delta", {}).get("content")
                if content:
                    assistant_content.append(content)
                    yield "data: " + json.dumps({"content": content}) + "\n\n"
        finally:
            response.close()

        if assistant_content:
            messages.append({"role": "assistant", "content": "".join(assistant_content)})
            redis_client.set(f"chat_history:{notebook_id}", json.dumps(messages))

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        stream_response(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
