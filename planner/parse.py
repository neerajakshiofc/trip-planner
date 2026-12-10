"""Turns text into trip fields. Rules by default; Claude if ANTHROPIC_API_KEY is set.
A field the user did not state is left out, never guessed here."""
import json, os, re
from datetime import date
from .data import DESTINATIONS

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10}
NUM = r"(\d+|" + "|".join(WORDS) + ")"
_int = lambda s: WORDS.get(s) or int(s)

STOP = set("""a an the my our i we me with for and or of on in to from under within budget total trip travel
go visit plan solo alone parents family friends wife husband people rupees rs inr day days week weekend
january february march april may june july august september october november december next this
redo yes no ok hello hi thanks help please""".split())

def guess_place(t, asked):
    """A likely place name. It is verified later by geocoding."""
    if "destination" in asked and re.fullmatch(r"\s*[a-z]+(?: [a-z]+)?\s*", t):
        words = t.split()
        return None if any(w in STOP for w in words) else " ".join(words)
    for pat in (r"\b(?:in|to|visit|visiting)\s+([a-z]{3,})", r"\bdays?\s+([a-z]{3,})", r"\b([a-z]{3,})\s+trip\b"):
        for word in re.findall(pat, t):
            if word not in STOP:
                return word

def rules(text, asked):
    t = text.lower().replace(",", "").replace("₹", " rs ")
    out = {}
    found = [d for d in DESTINATIONS if d in t]
    if found:
        out["destinations"] = found
    elif place := guess_place(t, asked):
        out["destinations"] = [place]
    if m := re.search(NUM + r"[\s-]*(day|week)", t):
        out["days"] = _int(m[1]) * (7 if m[2] == "week" else 1)
    elif re.search(r"\ba week\b", t):
        out["days"] = 7
    elif "weekend" in t:
        out["days"] = 2

    m = (re.search(r"(?:budget(?: is| of)?|rs\.?|inr|under|within)\s*(\d+(?:\.\d+)?)\s*(k\b|lakh)?", t)
         or re.search(r"(\d+(?:\.\d+)?)\s*(k\b|lakh)?\s*(?:rupees|rs\b|inr)", t)
         or re.search(r"\b(\d+(?:\.\d+)?)\s*(k\b|lakh)", t)
         or re.search(r"\b(\d{4,7})\b(?!-)()", t))
    if m:
        value = float(m[1]) * {"k": 1000, "lakh": 100000}.get(m[2], 1)
        if re.search(r"per (person|head)|each", t):
            out["per_person"] = True
        out["budget"] = int(value)

    if m := re.search(NUM + r"\s*(?:people|persons|adults|of us|travell?ers)", t):
        out["travellers"] = _int(m[1])
    elif re.search(r"\b(solo|alone|just me|myself)\b", t):
        out["travellers"] = 1
    elif not re.search(r"\b(family|friends|kids|children|group|colleagues|cousins)\b", t):
        people = 2 if "parents" in t else 0
        people += len(re.findall(r"\bmy (?:wife|husband|partner|friend|sister|brother|mom|mum|mother|dad|father)\b", t))
        if people:
            out["travellers"] = people + 1
        elif re.search(r"\b(i|i'm|me)\b", t) and not re.search(r"\b(we|us|our)\b", t):
            out["travellers"], out["assumed_solo"] = 1, True
    if re.search(r"\b(parents|grand\w+|elderly|senior|mom|mum|dad|mother|father)\b", t):
        out["easy"] = True
    if wanted := [w for w in ("temple", "beach", "museum", "fort") if re.search(rf"\b{w}", t)]:
        out["interests"] = wanted
    if m := re.search(r"\d{4}-\d{2}-\d{2}", t):
        try:
            out["start"] = date.fromisoformat(m[0]).isoformat()
        except ValueError:
            pass

    # a bare number answering a single question
    bare = re.fullmatch(r"\s*" + NUM + r"\s*", t)
    if bare and len(asked) == 1 and asked[0] in ("budget", "days", "travellers"):
        out = {asked[0]: _int(bare[1])}
    return out

def llm(text, asked):
    import anthropic
    system = ("Extract trip fields as JSON only. Keys: destinations (lowercase list), days (int), "
              "budget (int INR), per_person (bool), travellers (int, including the speaker), "
              "easy (bool: elderly or limited mobility), start (YYYY-MM-DD). "
              "OMIT any field not stated or directly implied. Never guess. "
              f"The message may answer a question about: {asked}.")
    msg = anthropic.Anthropic().messages.create(
        model=os.getenv("PLANNER_MODEL", "claude-haiku-5-5"), max_tokens=1000,
        system=system, messages=[{"role": "user", "content": text}])
    raw = "".join(b.text for b in msg.content if b.type == "text")
    return json.loads(raw[raw.index("{"): raw.rindex("}") + 1])

def parse(text, asked):
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            return {**rules(text, asked), **llm(text, asked)}, None
        except Exception as e:
            return rules(text, asked), f"LLM parsing failed ({type(e).__name__}); used rules"
    return rules(text, asked), None
