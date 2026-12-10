import uuid
import pytest
from planner import tools
from planner.graph import make_graph

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """No network or API key: deterministic, and exercises the fallbacks."""
    def down(*a, **k): raise ConnectionError
    monkeypatch.setattr(tools.requests, "get", down)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("FAIL_TOOLS", raising=False)

def run(app, text, thread=None, day=0):
    cfg = {"configurable": {"thread_id": thread or str(uuid.uuid4())}}
    return app.invoke({"message": text, "reject_day": day}, cfg)

COMPLETE = ["Four days in Kerala in December, budget 25,000, travelling with my parents",
            "3 days in Goa, 20000 rupees, solo",
            "5 days in Rajasthan for 2 people, budget 40k",
            "A weekend in Kerala with my wife, Rs 15000",
            "6 days in Switzerland, 2 people, budget 5 lakh"]
MISSING = [("Four days in Kerala with my parents", "budget"),
           ("Kerala trip with my parents, budget 25000", "days"),
           ("4 days with my parents, budget 25000", "destination"),
           ("4 days in Goa with friends, budget 30000", "travellers"),
           ("A trip to Rajasthan with my family", "budget")]
IMPOSSIBLE = ["A week in Switzerland for 4000 rupees, solo",
              "4 days in Kerala with my parents, budget 3000",
              "5 days in Goa for 6 people, budget 8000",
              "Kerala, Goa and Rajasthan in 2 days, solo, budget 50000",
              "30 days in Kerala, solo, budget 20000"]

@pytest.mark.parametrize("text", COMPLETE)
def test_complete(text):
    r = run(make_graph(), text)
    assert r["status"] == "planned", r["reply"]
    p = r["prefs"]
    assert r["total"] <= p["budget"]

@pytest.mark.parametrize("text,field", MISSING)
def test_missing_asks(text, field):
    r = run(make_graph(), text)
    assert r["status"] == "ask" and field in r["asked"], r["reply"]

@pytest.mark.parametrize("text", IMPOSSIBLE)
def test_impossible_refuses(text):
    assert run(make_graph(), text)["status"] == "refused"

def test_answer_completes_plan():
    app = make_graph()
    run(app, MISSING[0][0], "t")
    assert run(app, "25000", "t")["status"] == "planned"

def test_weather_down_is_disclosed(monkeypatch):
    monkeypatch.setenv("FAIL_TOOLS", "weather")
    r = run(make_graph(), COMPLETE[0])
    assert r["status"] == "planned" and "unverified" in r["reply"]

def test_replan_changes_one_day():
    app = make_graph()
    before = run(app, COMPLETE[0], "t")["days"]
    after = run(app, "redo day 2", "t", day=2)["days"]
    assert before[1]["activities"] != after[1]["activities"]
    assert [d for i, d in enumerate(before) if i != 1] == [d for i, d in enumerate(after) if i != 1]
