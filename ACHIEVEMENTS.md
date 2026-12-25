# Learning Agent — Project Achievements

## Project goal

This project started as a basic FastAPI application and grew into a local chat
interface that sends prompts to a Magnitude-hosted LLM and streams the model
response to a browser.

The main model used was:

`hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf`

## FastAPI server and first inference

We created a FastAPI app with:

- `app = FastAPI()` as the application instance.
- Pydantic request models for validated JSON request bodies.
- A `POST /query` route for chat requests.
- Redis-backed conversation history under `chat_history:test`.
- Static-file serving and a `/` route for the chat page.
- Uvicorn for running the ASGI application.

Our first successful inference used Magnitude's OpenAI-compatible endpoint:

`http://127.0.0.1:10100/inference/v1/chat/completions`

The URL only worked in the no-trailing-slash form. Requests to the trailing-slash
form returned 404. We also confirmed that the endpoint accepts `POST`; `GET`,
`HEAD`, and other probes did not represent the chat-completions request flow.

A successful basic request included the model identifier, messages, and
streaming option. The initial non-streaming implementation returned and displayed
the completed JSON response, giving us the first working inference result.

## Why streaming was introduced

Streaming was added so users can see response text as the model generates it,
instead of waiting for the entire inference response. This is useful for
perceived responsiveness, especially when reasoning or a long answer takes time.

The implementation was a proxy:

1. The browser sends `POST /query` to FastAPI.
2. FastAPI sends `POST` to Magnitude with `"stream": true`.
3. Magnitude increments the upstream SSE stream.
4. FastAPI parses and filters upstream chunks.
5. FastAPI forwards selected chunks to the browser as SSE.

This keeps the browser independent of the upstream Magnitude URL and lets FastAPI
control history, filtering, error handling, and the response format.

## Streaming structure

### Magnitude to FastAPI

Magnitude is OpenAI-compatible and uses text/event-stream SSE. An upstream chunk
is normally shaped similarly to:

```text
data: {"choices":[{"delta":{"role":"assistant","content":null}}]}

data: {"choices":[{"delta":{"reasoning_content":"..."}}]}

data: {"choices":[{"delta":{"content":"Hello"}}]}

data: [DONE]
```

The request asks for this behavior with:

```python
request_params = {
    "model": "hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf",
    "messages": messages,
    "stream": True,
}
```

FastAPI receives the upstream response incrementally using `requests`
`stream=True` and `response.iter_lines(decode_unicode=True)`.

It separates:

- `delta.reasoning_content`: internal/reasoning text.
- `delta.content`: final visible answer text.
- `[DONE]`: upstream completion.

### FastAPI to the frontend

FastAPI converts upstream chunks into its own SSE payload:

```text
data: {"reasoning_content":"..."}

data: {"content":"Hello"}

data: [DONE]
```

Each event is terminated by a blank line (`\n\n`). FastAPI uses
`StreamingResponse(stream_response(), media_type="text/event-stream")` to keep
the downstream HTTP response open and yield events as they arrive.

The frontend uses `fetch()` and `response.body.getReader()` because `/query`
is a `POST` endpoint; native `EventSource` is a natural fit for SSE `GET`
endpoints but not this request shape. The frontend uses a buffer so chunks
split across network reads can be assembled before parsing complete SSE events.

Reasoning is presented in a per-response `<details>`/`Reasoning` accordion,
collapsed when the user opens it and only revealed when reasoning events arrive.
Final answer chunks are appended directly to the assistant message.

## StreamingResponse challenges

Several implementation issues appeared while building the stream:

- A single HTTP request must remain open while a Python generator yields
  downstream events.
- Upstream requests must use `stream=True`; otherwise `requests` is not being
  consumed incrementally.
- Upstream SSE events must be recognized by `data:` and terminated by the
  upstream protocol, rather than assuming that every line is JSON.
- Downstream events need `\n\n` to delimit SSE events.
- Network reads can split or combine events, so frontend buffering is required.
- The upstream and downstream are two separate streams and should not be
  confused.
- Redis history should be updated carefully: the user message is stored before
  inference, and the completed assistant answer is added after the stream.
- Reasoning and final text were initially put into the wrong fields or variables
  while integrating both stream types.

The reasoning stream also revealed that streamed reasoning can make the UI appear
stuck even if final answer generation has not started. The backend therefore
supports filtering upstream reasoning while the frontend can separately choose
whether to display it.

## Endless-loop and repetition problems

The model showed a long repeated reasoning trace containing repeated planning
phrases such as “Wait…” and “Okay,” rather than proceeding reliably to a final
answer. There was not one single confirmed root cause; the following factors
needed to be separated:

- Conversation history may become large or polluted and influence later turns.
- Clearing Redis (`chat_history:test`) gives a fresh single-turn test and removes
  accumulated context from diagnosis.
- The model may have reasoning enabled by default.
- Prompt/chat-template behavior and model/server reasoning controls can affect
  whether the model emits reasoning or transitions to final content.
- A quantized GGUF/runtime/model-template mismatch can affect generation quality
  and end-of-response behavior.
- A finite output limit, upstream `finish_reason`, and direct Magnitude testing
  are useful to determine whether the loop is server/runtime behavior or an
  application-history issue.

For this Magnitude model, `/inference/v1/models` identified:

- Supported parameters including `reasoning` and `reasoning_effort`.
- Supported efforts `none` and `high`.
- `high`/reasoning enabled as the default.

We therefore added:

```python
"reasoning_effort": "none",
```

This setting was tested successfully against Magnitude and direct streaming
requests returned final `delta.content` instead of the reasoning stream for the
test prompts. Clearing Redis is still a useful isolation and recovery step:

```bash
curl -X DELETE http://127.0.0.1:8000/history
```

or:

```bash
redis-cli DEL chat_history:test
```

Redis should be cleared for a fresh baseline, not with `FLUSHALL` or `FLUSHDB`,
because those commands can affect unrelated applications. The loop should not be
attributed solely to Redis; reasoning controls and direct-server/model behavior
also contributed to diagnosis.

## Unicode artifact bug

When streamed emoji content was tested, text like `ðŸ‘‹` or control-character
byte sequences appeared in the result. This was mojibake, not a special
significance of the character `ð` in normal text.

The upstream response identified itself as `text/event-stream`; `requests`
defaulted its encoding for that type to ISO-8859-1. UTF-8 bytes were therefore
decoded using the wrong character encoding.

The fix was to set the upstream response encoding before iterating:

```python
response.raise_for_status()
response.encoding = "utf-8"

for line in response.iter_lines(decode_unicode=True):
    ...
```

The robust alternative is to consume raw lines and decode UTF-8 explicitly:

```python
for line in response.iter_lines(decode_unicode=False):
    if line:
        text = line.decode("utf-8")
```

## Current status

The project now has:

- A working FastAPI server.
- Successful Magnitude inference.
- Incremental upstream streaming.
- Incremental FastAPI-to-browser SSE.
- Final answer streaming.
- Optional reasoning accordion.
- Redis conversation history.
- A clear-history endpoint and direct Redis clearing procedure.
- Reasoning disabled through Magnitude's `reasoning_effort: "none"` setting.
- Explicit UTF-8 handling for upstream SSE.

Remaining areas for future hardening include upstream disconnection handling,
frontend error events, avoiding duplicated Redis writes, and a parser that
handles SSE edge cases more robustly than line-by-line assumptions.

## Error and timing stream events

Upstream chunks can include either `error` or `timings` instead of normal
`choices` content:

- If an upstream chunk contains `error`, FastAPI forwards
  `{"error": ...}` and stops the upstream stream.
- If an upstream chunk contains `timings`, FastAPI forwards
  `{"timings": ...}` as a normal SSE `data:` event.
- The frontend treats an error payload as terminal and cancels the stream.
- Timing payloads are shown in a collapsible response-details section.

We added these payloads because they provide useful operational insight:

- Timings help us understand how the local inference service performs, including
  prompt processing, first-token latency, generation speed, and model/runtime
  overhead. Seeing these values can help diagnose whether responses feel slow
  due to prompt processing, token generation, or another part of the pipeline.
- Memory failures are especially important for local inference. If the available
  memory is lower than the memory required by the request/model, the inference
  server can return an insufficient-memory error instead of a normal completion.
- Handling the error as a stream event lets the frontend show a useful failure
  immediately rather than leaving the chat waiting or displaying an unfinished
  response.
- The browser can cancel/stop its stream as soon as the error arrives, while
  still preserving the error message for the user.

For example, a memory-pressure response can include a message stating that
the service needs more bytes than are available. Surfacing this payload matters
because a memory error is a server/runtime condition, not necessarily an invalid
user prompt or a problem with FastAPI request formatting.

## PDF indexing with Qdrant and retrieval-augmented chat

We added a Python module that connects to a Qdrant container running through
Docker Desktop on `localhost:6333`. The module uses FastEmbed to generate vectors
and Qdrant to store and search PDF text. It supports a synchronous flow: upload
a PDF, save it locally, parse and chunk it, create embeddings, insert the chunks
into Qdrant, and later retrieve relevant chunks for chat prompts.

The main methods in `QdrantPdfStore` are:

- `__init__`: configures the Qdrant host and port, collection name, chunk size,
  overlap, and embedding model. It creates the embedding model, connects to
  Qdrant, and ensures that the configured collection exists.
- `_ensure_collection`: checks the available collections. If the PDF collection
  is missing, it generates a probe embedding to determine the vector dimension
  and creates the collection using cosine distance.
- `_chunks`: normalizes extracted page text and splits it into overlapping
  character-length chunks. Overlapping text helps preserve context across chunk
  boundaries.
- `parse_pdf`: opens a PDF with `pypdf`, extracts text page by page, and collects
  general file/PDF details such as path, file size, page count, title, and
  author.
- `store_pdf`: parses the PDF, chunks the text from each page, builds payload
  metadata, creates deterministic point IDs, generates vectors with FastEmbed,
  and upserts the points into Qdrant. It returns the number of chunks indexed.
- `query_store`: embeds a text query, searches the Qdrant collection, and returns
  the configured top matches (normally three).

During PDF upload, the upload route saves the received PDF under an upload ID,
records it in SQLite, and calls `store_pdf` synchronously. Chat queries call
`query_store`, use the returned payload text as context, and send it together
with the user's question to the local LLM. The upstream LLM response is then
streamed back to the browser as SSE.

The result format below is produced by `query_store`, not `store_pdf`
(which returns an indexed chunk count). One result contains:

- `id`: the deterministic Qdrant point identifier.
- `score`: the similarity score for the match.
- `payload`: the stored chunk and its metadata.

The payload is structured with fields such as:

- `text`: the extracted/chunked PDF text.
- `page_num`: the source PDF page.
- `chunk_num`: the chunk number within that page.
- `date_chunked`: the UTC timestamp used when the chunks were stored.
- `file_name`: the uploaded PDF's filename.
- `source_path`: the stored file's local path.
- `file_size_bytes`: the PDF size.
- `total_pages`: the PDF page count.
- `pdf_title` and `pdf_author`: PDF metadata, when available.

For example, a returned match can look like:

```json
[
  {
    "id": "05076fc5-8697-5341-b777-34b81bd9c6bf",
    "score": 0.6713915,
    "payload": {
      "text": "iii TABLE OF CONTENTS ...",
      "page_num": 3,
      "chunk_num": 1,
      "date_chunked": "2026-12-23T07:24:46.175472+00:00",
      "file_name": "ARYAN_CW_REPORT_FINAL_FORMATTED.pdf",
      "source_path": "/Users/aryantiwari/Desktop/CS/Learning Agent /uploads/1bfd026d-d228-4f34-8de8-a9d5a8b20229/ARYAN_CW_REPORT_FINAL_FORMATTED.pdf",
      "file_size_bytes": 2056716,
      "total_pages": 29,
      "pdf_title": null,
      "pdf_author": "Dev kumar"
    }
  }
]
```

Additional returned matches have the same shape and may come from different
pages or chunks. Because the text is embedded and searched semantically, the
top match's topic may differ from the user's literal keyword choices.

## Notebook-scoped document context

The application now supports separate notebooks with independent document
context. Each document record has a `notebook_id` field in SQLite, and PDF
chunks stored in Qdrant include the same `notebook_id` in their payload.

When retrieving context for a chat query, Qdrant applies an exact
`notebook_id` filter so the retrieved chunks come only from the selected
notebook. This prevents documents from one notebook from being used as retrieval
context for another notebook.

Notebook-scoped Qdrant results are combined with the chat prompt and sent to
the Magnitude-hosted inference API, making the RAG experience more useful for
working with multiple documents and keeping each notebook's relevant context
separate.

## Notebook data routes

The routes in `get_data.py` provide notebook-scoped metadata and history
access:

- `GET /uploaded_files`: accepts a `NotebookIdRequest` containing a
  `notebook_id` and queries SQLite's `uploads` table for matching records. At
  present, this route prints the matching rows; it does not yet return them in
  the HTTP response.
- `GET /chat_history`: accepts a `NotebookIdRequest` containing a
  `notebook_id`, reads Redis at `chat_history:{notebook_id}`, and returns the
  stored JSON chat history. If no history exists, it returns an empty list.
- `GET /notebooks/all`: reads all rows from the SQLite `notebooks` table and
  returns them.
- `GET /notebooks/new`: creates a notebook with a new UUID and inserts it into
  SQLite with an initial `"Untilted."` name, then returns the generated `id`.

These routes are the first API surface for listing and creating notebooks,
retrieving a notebook's uploaded-file metadata, and loading notebook-specific
chat history independently.

## Redis recovery with Docker

The local chat flow depended on Redis for conversation history. When Redis was
not running and the container was difficult to find in Docker Desktop, the
container was located and started from the CLI:

```bash
docker ps -a --filter name=redis_cnt
docker start redis_cnt
```

Once the Redis container was running, the application chat and history flow
worked correctly again. This was useful as a reminder that Docker Desktop is
not the only way to manage containers: named containers can be inspected and
started directly with `docker ps` and `docker start`.

## Streaming Markdown rendering

Copilot implemented frontend support for rendering Markdown returned by the
streaming LLM response as HTML. The user did not manually build this frontend;
the PDF upload controls, chat interface styling and behavior, and Markdown
rendering described here were implemented by Copilot.

As each streamed content event arrives, the assistant response is accumulated
and parsed on the frontend. The parser supports common Markdown elements,
including headings, paragraphs, unordered and ordered lists, emphasis, bold
text, inline code, fenced code blocks, and HTTP/HTTPS links. The generated HTML
is inserted into the assistant message bubble and restyled to remain readable
within the chat interface.

The frontend also escapes incoming text before converting Markdown, reducing
the risk of streamed model output being interpreted as raw HTML or script. The
rendering is intentionally implemented locally without requiring a Markdown
package or a page reload, so partial Markdown remains visible and improves as
additional streamed chunks arrive.

## Chat and PDF upload layout improvements

Copilot also moved the PDF upload controls out of the top navigation and into
a compact side-navigation document form. The side form includes a PDF file
picker, an upload-and-store action, and upload status feedback. This keeps
document actions separate from the chat header.

The streamed assistant response container was changed to use the full width of
its messages-area parent and to have no bubble background or padding of its own.
This allows Markdown-rendered responses to stretch naturally across the chat
content area instead of appearing as a limited-width colored response box.
