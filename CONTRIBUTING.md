# Contributing Guidelines

Thank you for considering contributing to Thinker! We welcome help with the FastAPI backend, Next.js frontend, PDF retrieval, documentation, and development workflow. Please read these guidelines before getting started.

---

## Code of Conduct

We are committed to maintaining a welcoming, supportive environment for all contributors. Please read and follow our [Code of Conduct](CODE_OF_CONDUCT.md).

- Be **respectful, courteous, and constructive** in all interactions.
- **Work together, not against each other** — we are all here to improve the project.
- Anyone who violates this code of conduct **may be banned without prior notice**.

For security vulnerabilities, do **not** open a public issue. Follow the reporting instructions in [SECURITY.md](SECURITY.md).

---

## Getting Started

### Prerequisites

Make sure the following tools are available on your machine:

- **Git**
- **Python 3.10 or newer**
- **Node.js 20.9 or newer** and npm
- **Docker Desktop or Docker Engine**
- An **OpenAI-compatible inference server**, such as Magnitude or Ollama

### Local Development Setup

1. **Fork** the repository on GitHub: `https://github.com/Aryan6600/Thinker`.
2. **Clone** your fork locally:

   ```bash
   git clone https://github.com/<your-username>/Thinker.git
   cd Thinker
   ```

3. **Add the upstream remote** so you can keep your fork in sync:

   ```bash
   git remote add upstream https://github.com/Aryan6600/Thinker.git
   ```

### Repository Structure

| Path | Description |
| --- | --- |
| `app.py`, `routes/` | FastAPI application and API endpoints. |
| `config.py`, `services.py` | Environment-based configuration and service clients. |
| `qdrant_pdf_store.py` | PDF extraction, chunking, and Qdrant search. |
| `frontend/` | Next.js and TypeScript application. |
| `docs/` | Project documentation and the static contribution page. |
| `.github/workflows/ci.yml` | Ruff, frontend lint, and frontend build checks. |

### Running the Application Locally

Start Redis Stack and Qdrant using the commands in the
[project setup guide](README.md#project-setup), and start your configured
inference server. Run the backend and frontend in separate terminals:

```bash
# Backend (activate .venv first)
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

```bash
# Frontend
cd frontend
npm run dev
```

Open `http://localhost:3000` to use Thinker. After changing frontend code,
refresh the browser page. Restart or reload the backend as needed after
changing Python code.

### Working on Backend Python Components *(Optional)*

For backend changes, activate the project virtual environment and install the
development requirements if you have not already:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

Run `ruff check .` before submitting Python changes. If you change environment
variables or service configuration, update `.env.example` without adding
credentials.

### Updating the Project Site (`docs/`)

`docs/index.html` is a standalone static page. Preview changes by opening it
in a browser. The current CI workflow checks Python and frontend changes; it
does not deploy the site automatically.

### First-Time Contributors

If this is your first time contributing to Thinker or to open source, start
with a small, well-scoped task. Issues labeled
[good first issue](https://github.com/Aryan6600/Thinker/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
are a good place to begin.

---

## How Contribution Works


### Good First Issues

- If you are new to open source, issues tagged as [good first issue](https://github.com/Aryan6600/Thinker/issues?q=is%3Aissue+state%3Aopen+label%3A%22good+first+issue%22) are a good place to start.
- Check whether an issue is assigned or already has an active pull request before taking it on.
- If someone is already working on an issue, coordinate with them or choose a different task.

For other work, browse [Thinker's open issues](https://github.com/Aryan6600/Thinker/issues?q=is%3Aissue+is%3Aopen+sort%3Aupdated-desc).

1. **Check existing issues first** to see if there is something you'd like to work on.
2. If you found a bug or have a new feature idea, **create a new issue** using the appropriate template in [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/):
   - [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md)
   - [Feature Request](.github/ISSUE_TEMPLATE/feature_request.md)
3. Comment with your proposed approach and ask whether you can take on the issue. You may use the [Assignment Template](templates/ASSIGNMENT.md).
4. Wait for it to be assigned; if asked any questions, respond to them.
5. Complete the work on a new branch and test it locally.
6. Open a PR using the [Pull Request Template](.github/PULL_REQUEST_TEMPLATE.md).
7. Respond to review comments.

---

## Before You Start

### Respect Other Contributors' Work and Time

- Check whether an issue already has an assignee or an active pull request before beginning work.
- If another contributor is working on it, coordinate with them or choose another task.

---

## Fork and Branch Workflow

1. Sync your local `main` branch with `upstream/main`:

   ```bash
   git fetch upstream
   git switch main
   git merge --ff-only upstream/main
   ```

2. Create a new branch for your issue (do not commit directly to `main`):

   ```bash
   git switch -c <type>/<short-description>
   ```

3. Make your changes and commit them with clear, descriptive messages:

   ```bash
   git status
   git add <files>
   git commit -m "<type>: concise description of the change"
   ```

4. Push the branch to your fork:

   ```bash
   git push -u origin <type>/<short-description>
   ```

5. Open a pull request against `Aryan6600/Thinker`'s `main` branch and fill out `.github/PULL_REQUEST_TEMPLATE.md`.

### Branch Naming Conventions

Use a short, lowercase prefix followed by a hyphenated description:

| Prefix | Use For | Example |
| --- | --- | --- |
| `feat/` | New features or enhancements | `feat/popup-category-filter` |
| `fix/` | Bug fixes | `fix/tooltip-positioning` |
| `docs/` | Documentation or project site updates | `docs/update-setup-guide` |
| `chore/` | Maintenance, config, or repo tooling | `chore/contributing-docs` |
| `refactor/` | Code restructuring without behavior changes | `refactor/text-chunking` |

---

## Creating a Pull Request

- Use the [Pull Request Template](.github/PULL_REQUEST_TEMPLATE.md) and give reviewers enough context to understand the change.
- Keep the pull request focused on the issue or change being addressed.
- Link the issue when applicable and explain any testing limitations.
- Mark the PR as a **draft** if you are still working on it.

---

## Code Contribution Guidelines

- **Keep changes minimal and focused:** Follow the existing Python, TypeScript, and formatting conventions. Reuse existing routes, service clients, and frontend components rather than duplicating logic.
- **Preserve user privacy:** Prompts and uploaded document content may be sent to a remote inference service if configured. Avoid sensitive logging and document any new data transmission.
- **Keep configuration aligned:** When changing environment variables or service configuration, update `.env.example` without adding real credentials.
- **Commit style:** Match the existing history using concise prefixes such as `feat:`, `fix:`, `docs:`, `chore:`, or `refactor:`.
- **Keep generated/local files out of Git:** Never commit `.env`, `frontend/.env.local`, API keys, `.venv/`, `node_modules/`, local databases, uploaded files, or build output.
- **Update docs when needed:** If setup, configuration, or user-facing behavior changes, update `README.md` or the relevant documentation.

---

## Testing Requirements

There is currently no automated unit-test suite. CI runs Ruff for Python and
lint/build checks for the frontend. Before submitting a pull request:

1. Run `ruff check .` for Python changes.
2. From `frontend/`, run `npm ci`, `npm run lint`, and `npm run build` for frontend changes.
3. For changes involving Redis, Qdrant, or inference, start the relevant services and manually verify the affected flow.
4. For changes to `docs/index.html`, open the page in a browser and check its layout.
5. In your pull request, list the exact checks you ran and identify anything you could not verify.

---

## Need Help?

If you have opened an issue or pull request and need guidance, ask in its
comments. For setup instructions, see the [README](README.md).