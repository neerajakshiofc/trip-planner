from datetime import date, timedelta
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from . import tools, anywhere
from .data import DESTINATIONS
from .parse import parse

class State(TypedDict, total=False):
    message: str
    reject_day: int
    prefs: dict
    asked: list
    rounds: int
    status: str      # ask | refused | error | planned
    reply: str
    days: list
    warnings: list
    banned: list
    tier: str
    free_only: bool
    total: int
    lines: list

QUESTIONS = {"destination": "where do you want to go (one city or region)?", "days": "how many days?",
             "budget": "what is your total budget in rupees, excluding travel to and from there?",
             "travellers": "how many people are travelling, including you?"}

def read(s):
    new, warn = parse(s["message"], s.get("asked", []))
    # a new destination after a finished answer is a new trip: drop old details
    fresh = s.get("status") not in (None, "ask") and "destinations" in new
    prefs = {**({} if fresh else s.get("prefs", {})), **new}
    warns = [warn] if warn else []
    for d in prefs.get("destinations", []):
        if d not in DESTINATIONS or DESTINATIONS[d].get("retry"):
            _, err = tools.safe("geocode", anywhere.register, d)
            if err:
                warns.append(err)
    return {"prefs": prefs, "warnings": warns}

def missing(p):
    m = []
    if len(p.get("destinations", [])) != 1: m.append("destination")
    for k in ("days", "budget", "travellers"):
        if k not in p: m.append(k)
    return m

def refuse(msg):
    return {"status": "refused", "rounds": 0, "reply": "I can't plan this as asked. " + msg}

def after_read(s):
    p = s["prefs"]
    dests = p.get("destinations", [])
    unknown = [d for d in dests if d not in DESTINATIONS]
    too_many = len(dests) > 1 and p.get("days", 99) < 3 * len(dests)
    bad_days = "days" in p and not 1 <= p["days"] <= 14
    past = "start" in p and p["start"] < date.today().isoformat()
    if unknown or too_many or bad_days or past:
        return "reject"
    return "ask" if missing(p) else "check"

def reject(s):
    p = s["prefs"]
    dests = p.get("destinations", [])
    if any(d not in DESTINATIONS for d in dests):
        return refuse(f"I couldn't look up {', '.join(dests)}. Check the spelling, try a nearby city, or retry.")
    if len(dests) > 1 and p.get("days", 99) < 3 * len(dests):
        return refuse(f"{len(dests)} destinations in {p['days']} day(s) leaves under 3 days each.")
    if "days" in p and not 1 <= p["days"] <= 14:
        return refuse("I plan trips of 1 to 14 days.")
    return refuse("That start date is in the past.")

def ask(s):
    m = missing(s["prefs"])
    rounds = s.get("rounds", 0) + 1 if m == s.get("asked") else 1
    if rounds > 2:
        return refuse("I still don't have: " + ", ".join(m) + ".")
    return {"status": "ask", "asked": m, "rounds": rounds,
            "reply": "Before I plan: " + " Also, ".join(QUESTIONS[k] for k in m)}

def budget_of(p):
    return p["budget"] * (p["travellers"] if p.get("per_person") else 1)

def check(s):
    """Cheapest conceivable trip, before calling any network tool."""
    p = s["prefs"]
    dest = DESTINATIONS[p["destinations"][0]]
    empty = [{"km": 0, "activities": []} for _ in range(p["days"])]
    low, lines = tools.cost(dest, "saver", p["travellers"], p["days"], empty)
    if low > budget_of(p):
        out = refuse(f"The cheapest option in my price table is about Rs {low}, your budget is Rs {budget_of(p)} "
                     f"(short by Rs {low - budget_of(p)}), before flights or any sightseeing.\n" + "\n".join(lines))
        return out
    return {"status": "ok", "tier": "standard", "free_only": False, "banned": []}

def pick(s, base, wet, drive_km, used):
    p, warn = s["prefs"], None
    options, warn = tools.safe("places", tools.places, base)
    if options is None:
        return [], warn
    options = [a for a in options if a["name"] not in used and (a["easy"] or not p.get("easy"))
               and not (s.get("free_only") and a["fee"])]
    options.sort(key=lambda a: not any(w in a["name"].lower() for w in p.get("interests", [])))
    if wet:
        options.sort(key=lambda a: not a["indoor"])
    hours, chosen = max(2, (6 if p.get("easy") else 8) - drive_km / 35), []
    for a in options:
        if a["hours"] <= hours and len(chosen) < (2 if p.get("easy") else 3):
            chosen.append(a)
            hours -= a["hours"]
    return chosen, None

def build(s):
    """Route, distances, weather, places."""
    p = s["prefs"]
    name, n = p["destinations"][0], p["days"]
    dest = DESTINATIONS[name]
    bases = dest["bases"] if p.get("easy") else dest.get("active_bases", dest["bases"])
    count = 1 if n <= 2 else 2 if n <= 5 else 3
    bases = bases[:count]
    route = [bases[i * len(bases) // n] for i in range(n)]
    start = date.fromisoformat(p["start"]) if "start" in p else date.today() + timedelta(days=7)
    warns, cache, days, used = list(s.get("warnings", [])), {}, [], set(s.get("banned", []))
    for base in bases:
        cache[base], err = tools.safe("weather", tools.weather, base, start, n)
        if err:
            warns.append(f"{err}: {base} weather is unverified; check before you go.")
    for i, base in enumerate(route):
        prev = route[i - 1] if i else route[0]
        # the last day returns to the arrival city
        legs = [(prev, base)] + ([(base, route[0])] if i == n - 1 else [])
        km = 0
        for a, b in legs:
            if a == b: continue
            d, err = tools.safe("distance", tools.road_km, a, b)
            if err:
                d = tools.estimate_km(a, b)
                warns.append(f"{err}: {a} to {b} is an estimate ({d} km).")
            km += d
        w = cache[base][i] if cache[base] else None
        acts, err = pick(s, base, bool(w and w["wet"]), km, used)
        if err:
            warns.append(f"{err}: day {i + 1} left unscheduled.")
        used |= {a["name"] for a in acts}
        days.append({"date": (start + timedelta(days=i)).isoformat(), "base": base, "km": km,
                     "weather": w, "activities": acts})
    for w in p.get("interests", []):
        if not any(w in a["name"].lower() for d in days for a in d["activities"]):
            warns.append(f"No {w} from my list fits this plan.")
    return {"days": days, "warnings": list(dict.fromkeys(warns))}

def price(s):
    p = s["prefs"]
    res, err = tools.safe("cost", tools.cost, DESTINATIONS[p["destinations"][0]], s["tier"],
                          p["travellers"], p["days"], s["days"])
    if err:
        return {"status": "error", "reply": f"{err}. I can't verify the budget, so I won't present a plan."}
    return {"total": res[0], "lines": res[1], "status": "ok"}

def after_price(s):
    if s["status"] == "error": return END
    if s["total"] <= budget_of(s["prefs"]): return "write"
    if s["tier"] == "standard" or not s["free_only"]: return "cheaper"
    return "too_expensive"

def cheaper(s):
    if s["tier"] == "standard":
        return {"tier": "saver"}
    return {"free_only": True}

def too_expensive(s):
    return refuse(f"Even with saver rooms and free sights it costs Rs {s['total']}, over your "
                  f"Rs {budget_of(s['prefs'])}. Try fewer days.\n" + "\n".join(s["lines"]))

def write(s):
    p, out = s["prefs"], []
    assume = []
    if "start" not in p: assume.append("start date one week from today")
    if p.get("assumed_solo"): assume.append("you are travelling alone")
    if p.get("easy"): assume.append("easy pace, no strenuous activity")
    assume.append("travel to/from the destination is NOT in the budget")
    out.append("Assumed: " + "; ".join(assume) + ".")
    if note := DESTINATIONS[p["destinations"][0]].get("note"):
        out.append("NOTE: " + note)
    for i, d in enumerate(s["days"], 1):
        w = d["weather"]
        wx = f"{w['tmax']}°C, {'wet' if w['wet'] else 'mostly dry'} ({w['kind']})" if w else "weather unknown"
        acts = ", ".join(a["name"] for a in d["activities"]) or "free time"
        why = "indoor options first because of rain" if w and w["wet"] else "fits the day's time limit"
        drive = f", drive {d['km']} km" if d["km"] else ""
        out.append(f"Day {i} ({d['date']}) {d['base']}{drive}: {acts}\n   {wx}; {why}.")
    out.append("\nBudget (static estimates):\n" + "\n".join(s["lines"]))
    out.append(f"Budget Rs {budget_of(p)} - total Rs {s['total']} = Rs {budget_of(p) - s['total']} spare")
    out += ["WARNING: " + w for w in s.get("warnings", [])]
    return {"status": "planned", "rounds": 0, "reply": "\n".join(out)}

def replan(s):
    """Change only the rejected day's activities."""
    i = s.get("reject_day", 0) - 1
    if not s.get("days") or not 0 <= i < len(s["days"]):
        return {"status": "error", "reply": "There is no such day to replan."}
    days = [dict(d) for d in s["days"]]
    banned = s.get("banned", []) + [a["name"] for a in days[i]["activities"]]
    used = set(banned) | {a["name"] for j, d in enumerate(days) if j != i for a in d["activities"]}
    w = days[i]["weather"]
    p = s["prefs"]
    dest = DESTINATIONS[p["destinations"][0]]
    for free_only in (s["free_only"], True):
        acts, err = pick({**s, "free_only": free_only}, days[i]["base"], bool(w and w["wet"]), days[i]["km"], used)
        days[i]["activities"] = acts
        total, lines = tools.cost(dest, s["tier"], p["travellers"], p["days"], days)
        if total <= budget_of(p):
            break
    warns = s.get("warnings", []) + ([err] if err else [])
    return {"days": days, "banned": banned, "total": total, "lines": lines, "warnings": warns, "status": "ok"}

def make_graph():
    g = StateGraph(State)
    for f in (read, reject, ask, check, build, price, cheaper, too_expensive, write, replan):
        g.add_node(f.__name__, f)
    g.add_conditional_edges(START, lambda s: "replan" if s.get("reject_day") else "read", ["replan", "read"])
    g.add_conditional_edges("read", after_read, ["reject", "ask", "check"])
    g.add_conditional_edges("check", lambda s: "build" if s["status"] == "ok" else END, ["build", END])
    g.add_edge("build", "price")
    g.add_conditional_edges("price", after_price, ["write", "cheaper", "too_expensive", END])
    g.add_edge("cheaper", "build")
    g.add_conditional_edges("replan", lambda s: "write" if s["status"] == "ok" else END, ["write", END])
    for n in ("reject", "ask", "too_expensive", "write"):
        g.add_edge(n, END)
    return g.compile(checkpointer=MemorySaver())
