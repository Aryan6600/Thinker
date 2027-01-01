<!-- PR title: type: concise description (for example, fix: preserve notebook selection) -->

### Description
Explain what changed and why.

### Related Issue
<!-- Use "Closes #<number>" or "Refs #<number>" when applicable. -->
Closes #<issue-number>

### Type of Change
- [ ] Bug fix
- [ ] Feature
- [ ] Refactor or maintenance
- [ ] Documentation
- [ ] CI or tooling

### Implementation Details
- Summarize the important changes.

### Testing
List the exact checks run and their results. Relevant checks include:

- `ruff check .` for Python changes
- `cd frontend && npm run lint` for frontend changes
- `cd frontend && npm run build` for frontend changes
- Manual verification with Redis, Qdrant, and the configured inference server
  for changes that depend on those services

State clearly what was not tested. The project does not currently have an
automated unit-test suite.

### Screenshots
Attach screenshots for user-visible frontend changes, or write "N/A".

### Checklist
- [ ] The change is focused and follows existing conventions.
- [ ] Relevant documentation and `.env.example` are updated if needed.
- [ ] No credentials, private user data, local databases, or generated output
  are included.
- [ ] The exact checks run and any untested areas are reported above.
