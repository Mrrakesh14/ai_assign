import json, sqlite3
from types import SimpleNamespace as NS
import pytest
from task1.agent import process
from task5.app import execute, run

class FakeClient:
    """Replays scripted model messages, so tests need no LLM."""
    def __init__(self, *messages):
        it = iter(messages)
        self.chat = NS(completions=NS(create=lambda **_: NS(choices=[NS(message=next(it))])))

def call(name, args):
    return NS(content=None, tool_calls=[NS(id="1", function=NS(name=name, arguments=json.dumps(args)))])

@pytest.mark.parametrize("text,cat,pri", [
    ("Breaker keeps tripping and there is smoke", "Electrical", "High"),
    ("Slight vibration in the pump bearing", "Mechanical", "Low"),
    ("Temperature sensor reading is erratic", "Sensor", "Medium"),
    ("Something feels odd", "Unknown", "Medium")])
def test_rules_and_storage(tmp_path, text, cat, pri):
    db = tmp_path / "t.db"
    r = process(text, db=db, offline=True)
    assert (r["category"], r["priority"]) == (cat, pri)
    assert sqlite3.connect(db).execute("SELECT count(*) FROM tickets").fetchone()[0] == 1

def test_llm_path_and_safety_override(tmp_path):
    fake = FakeClient(call("record_ticket", {"category": "Electrical", "priority": "Low", "reason": "x"}))
    r = process("Smoke from panel", db=tmp_path / "t.db", client=fake)
    assert r["source"] == "llm" and r["priority"] == "High"

def test_bad_llm_output_falls_back(tmp_path):
    bad = call("record_ticket", {"category": "Magic"})
    r = process("Belt is noisy", db=tmp_path / "t.db", client=FakeClient(bad, bad))
    assert r["source"] == "rules" and r["category"] == "Mechanical"

@pytest.mark.parametrize("args", [
    '{"hours":"5","cost_per_hour":10}', '{"hours":-1,"cost_per_hour":10}',
    '{"hours":1}', '{"hours":1,"cost_per_hour":1,"x":2}', 'not json'])
def test_strict_validation(args):
    assert execute("calculate_downtime", args)["status"] == "error"

def test_tool_loop():
    fake = FakeClient(call("calculate_downtime", {"hours": 5, "cost_per_hour": 200}),
                      NS(content="Downtime cost is 1000.", tool_calls=None))
    out = run("q", client=fake)
    assert out["tool_calls"][0]["result"] == {"downtime_cost": 1000}
