from fastapi import Response
import json
from . import redis_client, llmCache

def stream_response(response: Response, messages: list, notebook_id: str,
                    query: str, cached_response=None):
    assistant_content = ""
    if cached_response:
        assistant_content = cached_response[0]['response']
        yield "data:" + json.dumps({'content': assistant_content}) + "\n\n"
    else:
        try:
            assistant_content = []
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
            assistant_content = "".join(assistant_content)

    if assistant_content:
        if not cached_response:
            llmCache.store(
                prompt=query,
                response=assistant_content,
                filters={"notebook_id": notebook_id}
            )
        messages.append({"role": "assistant", "content": assistant_content})
        redis_client.set(f"chat_history:{notebook_id}", json.dumps(messages))

    yield "data: [DONE]\n\n"