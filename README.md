# Learning Agent - Project Achievements

## Setup and Running

### Prerequisites

- Git
- Python 3.10 or newer
- Node.js and npm
- Docker Desktop or Docker Engine
- Magnitude, running locally and serving an OpenAI-compatible inference API
- A model loaded in Magnitude; the default in this project is
  `hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf`

The application uses Python/FastAPI/Uvicorn for the backend, Next.js/React/TypeScript
for the web interface, Redis Stack/RedisVL for Redis-backed history and semantic
cache, Qdrant for notebook PDF retrieval, FastEmbed for embeddings, SQLite for
notebook/upload metadata, and Magnitude for model inference. Docker is used to
run the Redis and Qdrant services locally.

### Clone and install

```bash
git clone https://github.com/Aryan6600/Thinker.git
cd Thinker

# Backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Frontend
cd learning-agent-web
npm ci
cd ..
```

Create local environment settings:

```bash
cp .env.example .env
```

Edit `.env` if your Redis, Qdrant, CORS, or Magnitude endpoints differ. The
defaults expect Redis on `localhost:6379`, Qdrant on `localhost:6333`, the
frontend at `http://localhost:3000`, and Magnitude at
`http://127.0.0.1:10100`.

### Start Redis Stack and Qdrant with Docker

Redis Stack is used instead of plain Redis because RedisVL/semantic caching
requires RediSearch and related Redis Stack capabilities.

Create and start the containers:

```bash
docker run -d --name learning-agent-redis \
  -p 6379:6379 redis/redis-stack-server:latest

docker run -d --name learning-agent-qdrant \
  -p 6333:6333 \
  -v learning-agent-qdrant-data:/qdrant/storage \
  qdrant/qdrant:latest
```

If containers already exist, start them with:

```bash
docker start learning-agent-redis
docker start learning-agent-qdrant
```

Inspect or stop them with:

```bash
docker ps
docker stop learning-agent-redis learning-agent-qdrant
```

If Docker reports that a container name is already in place, remove only that
named container after confirming it is not needed, then run the create command
again:

```bash
docker rm learning-agent-redis
docker rm learning-agent-qdrant
```

Qdrant's dashboard is available at `http://localhost:6333/dashboard` when the
container is running.

### Start Magnitude and the application

Start Magnitude outside this repository, load the configured model, and make
sure its OpenAI-compatible chat-completions API is available at the URL in
`INFERENCE_URL` (`http://127.0.0.1:10100/inference/v1/chat/completions` by
default). Magnitude installation/start commands depend on the Magnitude
installation being used, so configure those separately and update `.env` to
match the running endpoint.

From the repository root, start the backend:

```bash
source .venv/bin/activate
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal, start the frontend:

```bash
cd learning-agent-web
npm run dev
```

Open `http://localhost:3000`. The backend API runs at
`http://127.0.0.1:8000`.

## Project Goal

Learning Agent started as a basic FastAPI application and evolved into a local
chat interface that sends prompts to a Magnitude-hosted LLM and streams model
responses to a browser.

The main model used was:

`hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf`

## FastAPI Server and First Inference

The initial application included:

- A FastAPI application instance.
- Pydantic request models for validated JSON request bodies.
- A `POST /query` route for chat requests.
- Redis-backed conversation history under `chat_history:test`.
- Static-file serving and a `/` route for the chat page.
- Uvicorn for running the ASGI application.

The first successful inference used Magnitude's OpenAI-compatible endpoint:

`http://127.0.0.1:10100/inference/v1/chat/completions`

The no-trailing-slash URL was successful. The trailing-slash form returned 404.
The endpoint accepted `POST`; `GET`, `HEAD`, and other probes did not represent
the chat-completions request flow.

A successful basic request included the model identifier, messages, and
streaming option. The initial non-streaming implementation displayed the
completed JSON response and provided the first working inference result.

## Why Streaming Was Introduced

Streaming lets users see response text as the model generates it instead of
waiting for the complete inference response. This improves perceived
responsiveness for reasoning traces and long answers.

The implemented proxy flow was:

1. The browser sends `POST /query` to FastAPI.
2. FastAPI sends `POST` to Magnitude with `"stream": true`.
3. Magnitude increments the upstream server-sent-event (SSE) stream.
4. FastAPI parses and filters upstream chunks.
5. FastAPI forwards selected chunks to the browser as SSE.

This keeps the browser independent of the upstream Magnitude URL and lets
FastAPI control history, filtering, error handling, and the response format.

## Streaming Structure

### Magnitude to FastAPI

Magnitude is OpenAI-compatible and uses SSE text streams. An upstream chunk is
normally shaped similarly to:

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
`stream=True` and `response.iter_lines(decode_unicode=True)`. It separates:

- `delta.reasoning_content`: internal/reasoning text.
- `delta.content`: final visible answer text.
- `[DONE]`: upstream completion.

### FastAPI to the Frontend

FastAPI converts upstream chunks into downstream SSE payloads:

```text
data: {"reasoning_content":"..."}

data: {"content":"Hello"}

data: [DONE]
```

Each event is terminated by a blank line (`\n\n`). FastAPI uses
`StreamingResponse(stream_response(), media_type="text/event-stream")` to keep
the downstream HTTP response open while generator events are yielded.

The frontend uses `fetch()` and `response.body.getReader()` because `/query`
is a `POST` endpoint. A frontend buffer assembles chunks that may be split or
combined across network reads before complete SSE events are parsed.

Reasoning can be presented in a per-response accordion, while final answer
chunks are appended directly to the assistant message.

## Streaming Response Challenges

Building the stream required addressing several implementation issues:

- Keeping one HTTP request open while a Python generator yields events.
- Using upstream `stream=True` instead of consuming the entire response at once.
- Recognizing upstream `data:` SSE lines and protocol completion.
- Terminating downstream events with `\n\n`.
- Buffering frontend reads because network reads can split or combine events.
- Keeping the upstream and downstream streams separate.
- Updating Redis carefully: storing the user message before inference and
  adding the completed assistant answer after the stream.
- Correctly separating reasoning and final text fields during integration.

The reasoning stream can make the UI appear stuck if final answer generation
has not begun. The backend therefore supports filtering upstream reasoning,
while the frontend can separately choose whether to display it.

## Debugging and Reliability

### Endless-loop and Repetition Problems

The model could emit long repeated reasoning traces containing phrases such
as "Wait..." and "Okay," instead of proceeding reliably to a final answer.
There was no single confirmed root cause, so several factors were isolated:

- Conversation history may become large or polluted and influence later turns.
- Clearing Redis (`chat_history:test`) provides a fresh single-turn test and
  removes accumulated context.
- The model may have reasoning enabled by default.
- Prompt and chat-template behavior can affect reasoning and final-answer
  transitions.
- A quantized GGUF/runtime/model-template mismatch can affect generation
  quality and end-of-response behavior.
- Output limits, upstream `finish_reason`, and direct Magnitude testing help
  distinguish server/runtime behavior from application-history issues.

For this Magnitude model, `/inference/v1/models` identified supported
`reasoning` and `reasoning_effort` parameters, supported efforts of `none` and
`high`, and `high`/reasoning enabled as the default.

The application added:

```python
"reasoning_effort": "none",
```

This setting was tested successfully against Magnitude; direct streaming tests
for the test prompts returned final `delta.content` instead of a reasoning
stream. Clearing Redis remains useful for fresh baseline testing:

```bash
curl -X DELETE http://127.0.0.1:8000/history
```

or:

```bash
redis-cli DEL chat_history:test
```

Redis should be cleared for a fresh baseline rather than using `FLUSHALL` or
`FLUSHDB`, because those commands can affect unrelated applications. The loop
should not be attributed solely to Redis; reasoning controls and direct
model/server behavior were also relevant.

### Unicode Artifact Bug

When streamed emoji content was tested, text such as `ðŸ‘‹` or control-character
byte sequences appeared in the result. This was mojibake, not a special
significance of the character `ð`.

The upstream SSE response identified itself as `text/event-stream`, for which
`requests` can default to ISO-8859-1. UTF-8 bytes could therefore be decoded
using the wrong character encoding.

The fix was to set the upstream response encoding before iterating:

```python
response.raise_for_status()
response.encoding = "utf-8"

for line in response.iter_lines(decode_unicode=True):
    ...
```

A robust alternative is to consume raw lines and decode UTF-8 explicitly:

```python
for line in response.iter_lines(decode_unicode=False):
    if line:
        text = line.decode("utf-8")
```

### Redis Recovery with Docker

The local chat flow depends on Redis for conversation history. If Redis is not
running and the container is difficult to find in Docker Desktop, it can be
located and started from the CLI:

```bash
docker ps -a --filter name=redis_cnt
docker start redis_cnt
```

Once the Redis container was running, the application chat and history flow
worked correctly again. Docker Desktop is not required for every container
operation; named containers can be inspected and started with `docker ps` and
`docker start`.

## Error and Timing Stream Events

Upstream chunks can include either `error` or `timings` instead of normal
`choices` content:

- If an upstream chunk contains `error`, FastAPI forwards `{"error": ...}` and
  stops the upstream stream.
- If an upstream chunk contains `timings`, FastAPI forwards
  `{"timings": ...}` as a normal SSE `data:` event.
- The frontend treats an error payload as terminal and cancels the stream.
- Timing payloads can be shown in a collapsible response-details section.

These payloads provide useful operational insight:

- Timings help show prompt-processing, first-token, generation, and
  model/runtime overhead.
- Memory failures can occur when available memory is lower than that required
  by the model/request.
- Handling errors as stream events lets the frontend show failure immediately
  instead of leaving the chat waiting or displaying an unfinished response.
- The browser can stop the stream as soon as an error arrives while preserving
  the message for the user.

## PDF Indexing with Qdrant and Retrieval-Augmented Chat

The application added a Python module that connects to a Qdrant container
running through Docker Desktop on `localhost:6333`. The module uses FastEmbed
for vectors and Qdrant to store and search PDF text.

The synchronous PDF flow uploads a PDF, saves it locally, parses and chunks
it, creates embeddings, inserts chunks into Qdrant, and later retrieves relevant
chunks for chat prompts.

The main methods in `QdrantPdfStore` are:

- `__init__`: configures the Qdrant host and port, collection name, chunk size,
  overlap, and embedding model; creates the embedding model, connects to
  Qdrant, and ensures the collection exists.
- `_ensure_collection`: checks available collections. If the PDF collection is
  missing, it generates a probe embedding to determine vector dimension and
  creates the collection using cosine distance.
- `_chunks`: normalizes extracted page text and splits it into overlapping
  character-length chunks.
- `parse_pdf`: opens a PDF with `pypdf`, extracts text page by page, and collects
  file/PDF details such as path, file size, page count, title, and author.
- `store_pdf`: parses the PDF, chunks text from each page, builds payload
  metadata, creates deterministic point IDs, generates vectors with FastEmbed,
  and upserts points into Qdrant.
- `query_store`: embeds a text query, searches the Qdrant collection, and returns
  the configured top matches.

During upload, the route saves the received PDF under an upload ID, records it
in SQLite, and calls `store_pdf` synchronously. Chat queries call `query_store`,
use returned payload text as context, and send the context with the user's
question to the local LLM. The upstream LLM response is streamed back to the
browser as SSE.

The `query_store` result format includes:

- `id`: the deterministic Qdrant point identifier.
- `score`: the similarity score.
- `payload`: the stored chunk and metadata.

Payload fields can include text, page number, chunk number, chunk timestamp,
file name, source path, file size, total pages, PDF title, and PDF author.
Additional matches can come from different pages or chunks. Because the text is
embedded and searched semantically, the top match's topic may differ from the
user's literal keyword choices.

## Notebook-Scoped Document Context

The application supports separate notebooks with independent document context.
Each document record has a `notebook_id` field in SQLite, and PDF chunks stored
in Qdrant include the same `notebook_id` in their payload.

When a chat query is retrieved, Qdrant applies an exact `notebook_id` filter so
the retrieved chunks come only from the selected notebook. This prevents
documents from one notebook from being used as retrieval context for another.

Notebook-scoped Qdrant results are combined with the chat prompt and sent to
the Magnitude-hosted inference API.

## Notebook Data Routes

The routes in `get_data.py` provide notebook-scoped metadata and history access:

- `GET /uploaded_files`: accepts a `NotebookIdRequest` containing a
  `notebook_id` and queries SQLite's `uploads` table for matching records.
- `GET /chat_history`: accepts a `NotebookIdRequest`, reads
  `chat_history:{notebook_id}` from Redis, and returns stored JSON chat history
  or an empty list.
- `GET /notebooks/all`: reads all rows from the SQLite `notebooks` table.
- `GET /notebooks/new`: creates a notebook with a UUID and inserts it into
  SQLite with an initial untitled name.

These routes form the API surface for listing and creating notebooks,
retrieving notebook uploaded-file metadata, and loading notebook-specific chat
history independently.

## Current Status

The project now has:

- A working FastAPI server.
- Successful Magnitude inference.
- Incremental upstream and FastAPI-to-browser streaming.
- Final answer streaming.
- Optional reasoning support.
- Redis conversation history.
- A clear-history endpoint and direct Redis clearing procedure.
- Reasoning disabled through Magnitude's `reasoning_effort: "none"` setting.
- Explicit UTF-8 handling for upstream SSE.
- PDF parsing, chunking, embedding, and Qdrant storage.
- Retrieval-augmented chat with notebook-scoped context.
- Notebook and uploaded-document metadata routes.

Remaining areas for future hardening include upstream disconnection handling,
frontend error events, avoiding duplicated Redis writes, and robust handling
of SSE edge cases.

## Future Development

- Add semantic caching to reuse relevant responses or retrieved results for
  similar queries, reduce repeated inference and retrieval work, and improve
  latency.
- Add support for audio and video files.
- Add an audio overview of uploaded material to make documents and other
  sources easier to review in spoken form.
- Replace or supplement the current rank-based/news approach with a more
  capable system. The current news experience is rank-based, while an agentic
  loop system would be better for planning, retrieving, evaluating, and
  refining results dynamically.
- Explore an agentic loop that can select tools and sources, verify intermediate
  results, iterate on gaps, and return a more grounded final response.
