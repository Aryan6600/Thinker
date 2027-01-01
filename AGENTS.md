# Agent Guidelines

These instructions apply to coding agents working in the Thinker
repository.

## Understand the Project

- Read [README.md](README.md) for setup, services, and configuration.
- Read [frontend/README.md](frontend/README.md) before changing frontend setup
  or scripts.
- Reuse existing service clients, route patterns, and UI components before
  introducing new implementations.
- Keep changes focused on the request and update directly related
  documentation.

## Project-Specific Practices

- Backend code is Python/FastAPI. Run `ruff check .` after Python changes.
- Frontend code is Next.js/TypeScript. From `frontend/`, run
  `npm run lint` and `npm run build` after frontend changes.
- The project has no automated unit-test suite currently; do not claim tests
  passed unless they were actually run.
- Redis, Qdrant, SQLite, uploaded PDFs, and the configured inference endpoint
  may contain or process user data. Do not log or expose private document
  contents, prompts, credentials, or personal information.
- Treat `.env`, `frontend/.env.local`, local databases, uploaded files, and
  generated build output as local data. Do not add them to commits.
- Keep `.env.example` synchronized with configuration changes, without adding
  secrets or real credentials.

## Issues and Pull Requests

- Use the issue forms in `.github/ISSUE_TEMPLATE/` when drafting or filing an
  issue.
- Use `.github/PULL_REQUEST_TEMPLATE.md` when preparing a pull request.
- Verify statements in issue and pull request descriptions against the
  repository and actual test results. Leave no unfilled placeholders in a
  submitted description.
- For security vulnerabilities, use the private reporting instructions in
  [SECURITY.md](SECURITY.md), not a public issue.
