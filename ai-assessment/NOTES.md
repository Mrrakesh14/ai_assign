# Design notes

## Assumptions
- One complaint describes one issue, in English.
- Costs share a single currency.
- A single user runs the tools locally.

## Trade-offs
- Plain SDK instead of an agent framework: less code and easier to inspect.
- SQLite: zero setup, but limited concurrent writes.
- Rule fallback keeps complaints from being lost, but is much less accurate than an LLM
  and does not understand negation ("no smoke" still counts as danger).
- The safety override prefers false alarms over missed hazards.
- Summaries are extractive (first two sentences): no hallucination, but shallow.
- Strict validation rejects numbers sent as strings; the model gets the error and can retry.
- The final answer text is model-written; `tool_calls[].result` is the authoritative figure.

## Production improvements
- Labelled evaluation set measuring category and priority accuracy.
- PostgreSQL, a REST API with authentication, and schema migrations.
- Human review queue for Unknown and High tickets.
- Retries with backoff, structured tracing, and redaction of sensitive log data.
- Containerisation and CI running the tests.
