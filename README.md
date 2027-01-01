# Learning Agent

Learning Agent is a local-first study assistant with notebook-scoped chat and
PDF retrieval. It uses a FastAPI backend, a Next.js frontend, Redis Stack for
chat history and semantic cache, Qdrant for PDF search, and a local
OpenAI-compatible inference server.

## Project setup

### Prerequisites

- Git
- Python 3.10 or newer
- Node.js 20.9 or newer and npm
- Docker Desktop or Docker Engine
- A local inference server (Magnitude, Ollama, or another compatible server)

### Clone the project and install dependencies

```bash
git clone https://github.com/Aryan6600/Thinker.git
cd Thinker

# Backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Frontend
cd frontend
npm ci
cd ..
```

On Windows PowerShell, activate the virtual environment with
`.venv\Scripts\Activate.ps1`.

Create your local settings file:

```bash
cp .env.example .env
```

The defaults expect Redis Stack at `localhost:6379`, Qdrant at
`localhost:6333`, the frontend at `http://localhost:3000`, and Magnitude's
OpenAI-compatible API at
`http://127.0.0.1:10100/inference/v1/chat/completions`.

### Start Redis Stack and Qdrant

Both services can be run locally in Docker. Redis Stack is required for the
RedisVL semantic cache features.

```bash
docker run -d --name learning-agent-redis \
  -p 6379:6379 redis/redis-stack-server:latest

docker run -d --name learning-agent-qdrant \
  -p 6333:6333 \
  -v learning-agent-qdrant-data:/qdrant/storage \
  qdrant/qdrant:latest
```

If you already created these containers, start them with
`docker start learning-agent-redis learning-agent-qdrant`. Qdrant's dashboard
is available at `http://localhost:6333/dashboard`.

### Configure local model inference

The backend sends streaming chat-completion requests to the URL in
`INFERENCE_URL`. Configure `.env` to match whichever local server you run.

#### Magnitude (project default)

Install and start Magnitude separately, load this model (or another model
available in your Magnitude setup), and enable its OpenAI-compatible chat
completions endpoint:

```text
hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf
```

The project defaults to Magnitude's local endpoint. If your server uses a
different address or model, update `INFERENCE_URL` and `INFERENCE_MODEL` in
`.env`.

#### Ollama

Install Ollama. A small Qwen model suitable for trying local inference is:

If Ollama is not already running, start its server in a separate terminal:

```bash
ollama serve
```

Then download the model:

```bash
ollama pull qwen2.5:3b
```

Ollama's OpenAI-compatible chat-completions endpoint is
`http://localhost:11434/v1/chat/completions`. Set these values in `.env`:

```dotenv
INFERENCE_URL=http://localhost:11434/v1/chat/completions
INFERENCE_MODEL=qwen2.5:3b
INFERENCE_REASONING_EFFORT=none
```

Use the exact model tag shown by `ollama list` for `INFERENCE_MODEL`.

#### Another local inference server

Set `INFERENCE_URL` to that server's **OpenAI-compatible chat completions**
endpoint and `INFERENCE_MODEL` to a model it has loaded. The endpoint must
accept streaming chat-completions requests (`messages` and `stream: true`) and
return server-sent events. This backend also sends the
`reasoning_effort` field, so the server must accept or ignore that field.

### Run the application

With Docker services and your inference server running, open two terminals in
the repository:

```bash
# Terminal 1: backend (activate .venv first)
source .venv/bin/activate
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

```bash
# Terminal 2: frontend
cd frontend
npm run dev
```

Open `http://localhost:3000`. The backend API is at
`http://127.0.0.1:8000`; its interactive API documentation is at
`http://127.0.0.1:8000/docs`. To point the frontend at a backend on another
address, set `NEXT_PUBLIC_FASTAPI_URL` in `frontend/.env.local` and restart the
frontend development server.

For frontend-specific instructions and screenshots, see
[frontend/README.md](./frontend/README.md).

## Project Goal

Learning Agent started as a basic FastAPI application and evolved into a local
chat interface that sends prompts to a Magnitude-hosted LLM and streams model
responses to a browser.

The main model used was:

`hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf`

For the implementation history and technical notes, see
[docs/project-history.md](./docs/project-history.md).
