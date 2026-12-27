# AI Developer Assessment: Task 1 + Task 5

## Setup (Python 3.10+)
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

## LLM (pick one)
**Ollama (default, local, free):** install Ollama, then `ollama pull llama3.1`.

**Any OpenAI-compatible API:** set `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`
(the model must support tool calling).

## Run (from the project root)
    python -m task1.agent "Motor is sparking and has stopped"
    python -m task1.agent --file samples/complaints.txt
    python -m task1.agent --file samples/complaints.txt --offline   # no LLM needed
    python -m task5.app "Press was down 6 hours at 450 per hour. Cost?"
    pytest -q                                                      # no LLM needed

## How it works
**Task 1** (`task1/agent.py`): complaint → LLM calls `record_ticket` → Pydantic
validation (one retry) → rule fallback if that fails → safety override (smoke, fire,
sparks force High) → SQLite `maintenance.db` → JSON. `source` shows `llm` or `rules`.

**Task 5** (`task5/app.py`): the LLM chooses among `calculate_downtime`,
`estimate_repair_cost`, `generate_summary` → strict schema validation → execution →
result or error returned to the model (max 5 rounds) → structured JSON.
Decisions, arguments, results and final response are logged to `logs/task5.log`.

## Samples
Inputs are in `samples/`. `samples/task1_output_offline.json` is real output from
rule mode. Sample queries for Task 5 are in `samples/queries.txt`.
