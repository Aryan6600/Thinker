# Security Policy

Thinker is a local-first study assistant in the `Aryan6600/Thinker`
repository. Its backend stores uploaded PDFs and notebook/chat data locally by
default, using SQLite, Redis, and Qdrant. Chat requests are sent to the
OpenAI-compatible endpoint configured by `INFERENCE_URL`; that endpoint may be
local or remote depending on your configuration. Treat documents, prompts, and
responses as sensitive and review the privacy and security practices of any
remote services you configure.

## Supported Versions

Security fixes are made against the latest code on the `main` branch. The
project does not currently publish a separate supported-version schedule.

## Reporting a Vulnerability

Please do not report security vulnerabilities in public issues or pull
requests. Use GitHub Private Vulnerability Reporting for
[Aryan6600/Thinker](https://github.com/Aryan6600/Thinker/security/advisories/new).
If private reporting is unavailable, contact the repository owner privately
through [GitHub](https://github.com/Aryan6600).

Include a concise description, the affected component or configuration, the
potential impact, and steps to reproduce in a local or otherwise authorized
environment. Please avoid including real documents, credentials, personal
information, or other sensitive data in a report.

## Responsible Disclosure

Give maintainers reasonable time to investigate and address a report before
public disclosure. Do not access or modify data that is not yours, and do not
test against systems or services without authorization. Maintainers will
coordinate next steps with the reporter where possible.
