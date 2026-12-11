import json, os
import requests
from .data import _a
from dotenv import load_dotenv

load_dotenv(encoding="utf-8-sig")

def attractions(city, country, default_fee):
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    prompt = (f"List 12 real, well-known sights in or near {city}, {country} for a tourist. "
              'Return only a JSON array of objects with keys: "name" (string), "hours" (number, visit length), '
              '"indoor" (boolean), "easy" (boolean, false if it needs long walking or climbing), '
              '"fee_inr" (integer, approximate adult entry fee in rupees). '
              "Include temple, beach, fort or museum in the name where it applies.")
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json"}},
        timeout=60)
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    items = json.loads("".join(p.get("text", "") for p in parts))
    return [_a(i["name"], int(i.get("fee_inr", default_fee)), float(i.get("hours", 2)),
               easy=bool(i.get("easy", False)), indoor=bool(i.get("indoor", False))) for i in items]