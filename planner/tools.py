import math, os
from datetime import date, timedelta
import requests
from .data import COORDS, PLACES

def _check_forced_failure(name):
    if name in os.getenv("FAIL_TOOLS", "").split(","):
        raise RuntimeError("forced failure")

def safe(name, fn, *args, retries=1):
    """Run a tool with one retry. Returns (result, error_message)."""
    err = None
    for _ in range(retries + 1):
        try:
            _check_forced_failure(name)
            return fn(*args), None
        except Exception as e:
            err = f"{name} tool failed ({type(e).__name__})"
    return None, err

def weather(base, start, days):
    """Open-Meteo forecast; beyond its horizon, last year's actuals (labelled)."""
    lat, lon = COORDS[base]
    s, e = start, start + timedelta(days=days - 1)
    url, kind = "https://api.open-meteo.com/v1/forecast", "forecast"
    daily = "temperature_2m_max,precipitation_probability_max"
    if (e - date.today()).days > 15:
        url, kind = "https://archive-api.open-meteo.com/v1/archive", "last year, NOT a forecast"
        s, e = s - timedelta(days=365), e - timedelta(days=365)
        daily = "temperature_2m_max,precipitation_sum"
    r = requests.get(url, timeout=8, params={"latitude": lat, "longitude": lon, "daily": daily,
                     "timezone": "auto", "start_date": s.isoformat(), "end_date": e.isoformat()})
    r.raise_for_status()
    d = r.json()["daily"]
    out = []
    for i in range(days):
        if kind == "forecast":
            wet = (d["precipitation_probability_max"][i] or 0) >= 60
        else:
            wet = (d["precipitation_sum"][i] or 0) >= 5
        out.append({"tmax": d["temperature_2m_max"][i], "wet": wet, "kind": kind})
    return out

def road_km(a, b):
    (la, lo), (lb, lob) = COORDS[a], COORDS[b]
    r = requests.get(f"https://router.project-osrm.org/route/v1/driving/{lo},{la};{lob},{lb}",
                     params={"overview": "false"}, timeout=8)
    r.raise_for_status()
    return round(r.json()["routes"][0]["distance"] / 1000)

def estimate_km(a, b):
    """Fallback: straight-line distance x 1.4 road factor."""
    la, lo, lb, lob = map(math.radians, (*COORDS[a], *COORDS[b]))
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lob - lo) / 2) ** 2
    return round(2 * 6371 * math.asin(math.sqrt(h)) * 1.4)

def places(base):
    return PLACES[base]

def cost(dest, tier, n, days, plan_days):
    """Returns (total, arithmetic lines)."""
    rooms, nights, cars = math.ceil(n / 2), days - 1, math.ceil(n / 4)
    room, food = dest["room"][tier], dest["food"][tier]
    stay, meals = rooms * room * nights, n * food * days
    lines = [f"Stay ({tier}): {rooms} room(s) x {room} x {nights} night(s) = {stay}",
             f"Food: {n} x {food} x {days} day(s) = {meals}"]
    if dest["pass"]:
        move = n * dest["pass"] * days
        lines.append(f"Transit: {n} x {dest['pass']} x {days} = {move}")
    else:
        move = 0
        for i, d in enumerate(plan_days, 1):
            if d["km"]:
                c = cars * max(dest["car_min"], d["km"] * dest["per_km"])
                lines.append(f"Day {i} car: {cars} x max({dest['car_min']}, {d['km']} km x {dest['per_km']}) = {c}")
            else:
                c = cars * dest["auto"]
                lines.append(f"Day {i} local auto: {cars} x {dest['auto']} = {c}")
            move += c
    fees = sum(a["fee"] for d in plan_days for a in d["activities"])
    lines.append(f"Entry fees: {n} x {fees} = {n * fees}")
    sub = stay + meals + move + n * fees
    buf = round(sub * 0.10)
    lines += [f"Subtotal = {sub}", f"10% buffer = {buf}", f"TOTAL = {sub + buf}"]
    return sub + buf, lines
