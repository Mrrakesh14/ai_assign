"""Structured tool calling: the LLM picks tools, we validate and execute them."""
import argparse, json, logging, os, re
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from llm import MODEL, get_client, tool_spec

log = logging.getLogger("task5")

class Strict(BaseModel):
    # strict: no "5" -> 5 coercion; forbid: no invented arguments
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)

class Downtime(Strict):
    hours: float = Field(ge=0, le=8760)
    cost_per_hour: float = Field(ge=0)

class Repair(Strict):
    parts_cost: float = Field(ge=0)
    labor_cost: float = Field(ge=0)

class Summary(Strict):
    report_text: str = Field(min_length=10, max_length=5000)

def calculate_downtime(a: Downtime):
    return {"downtime_cost": round(a.hours * a.cost_per_hour, 2)}

def estimate_repair_cost(a: Repair):
    return {"repair_cost": round(a.parts_cost + a.labor_cost, 2)}

def generate_summary(a: Summary):
    # Extractive on purpose: deterministic, and cannot invent facts.
    parts = re.split(r"(?<=[.!?])\s+", a.report_text.strip())
    return {"summary": " ".join(parts[:2])}

TOOLS = {
    "calculate_downtime": (Downtime, calculate_downtime, "Cost of equipment downtime"),
    "estimate_repair_cost": (Repair, estimate_repair_cost, "Total of parts and labour cost"),
    "generate_summary": (Summary, generate_summary, "Summarise a maintenance report"),
}
PROMPT = ("You are a maintenance assistant. Use tools for any calculation or summary. "
          "Never invent missing values; ask for them. Base figures on tool results only.")

def execute(name: str, raw_args: str) -> dict:
    if name not in TOOLS:
        return {"status": "error", "error": f"unknown tool {name}"}
    schema, fn, _ = TOOLS[name]
    try:
        return {"status": "ok", "result": fn(schema.model_validate_json(raw_args))}
    except ValidationError as e:
        return {"status": "error", "error": e.errors(include_url=False, include_context=False, include_input=False)}

def run(query: str, client=None, max_rounds=5) -> dict:
    client = client or get_client()
    specs = [tool_spec(n, d, s) for n, (s, _, d) in TOOLS.items()]
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": query}]
    calls = []
    for _ in range(max_rounds):
        msg = client.chat.completions.create(
            model=MODEL, messages=messages, tools=specs, temperature=0).choices[0].message
        if not msg.tool_calls:
            out = {"query": query, "tool_calls": calls, "answer": msg.content or ""}
            log.info("final_response %s", json.dumps(out))
            return out
        log.info("model_decision call=%s", [c.function.name for c in msg.tool_calls])
        messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
            {"id": c.id, "type": "function", "function": {
                "name": c.function.name, "arguments": c.function.arguments}}
            for c in msg.tool_calls]})
        for c in msg.tool_calls:
            log.info("tool_arguments %s %s", c.function.name, c.function.arguments)
            res = execute(c.function.name, c.function.arguments)
            log.info("tool_result %s", json.dumps(res))
            calls.append({"name": c.function.name, "arguments": c.function.arguments, **res})
            messages.append({"role": "tool", "tool_call_id": c.id, "content": json.dumps(res)})
    out = {"query": query, "tool_calls": calls, "answer": "Stopped: tool round limit reached."}
    log.info("final_response %s", json.dumps(out))
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    a = ap.parse_args()
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s",
                        handlers=[logging.FileHandler("logs/task5.log"), logging.StreamHandler()])
    print(json.dumps(run(a.query), indent=2))
