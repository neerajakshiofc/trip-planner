# Trip Planner Agent (LangGraph)

**Live demo:** https://trip-planner-knkupj2guer3nk5yuendim.streamlit.app/

Tell it where you want to go, for how many days, with how many people and on what budget. It builds a day-by-day plan and checks that the cost fits your budget.

## What it can do

- Plans trips to **Kerala, Goa, Rajasthan or Switzerland** (1 to 14 days)
- Asks you when important details are missing
- Looks for cheaper options if the plan costs too much
- Says no when a trip cannot work, instead of making something up
- Redoes a single day (type `redo day 2`)

## Tech stack

| Part | Technology |
|---|---|
| Language | Python |
| Agent workflow | LangGraph |
| Web app | Streamlit (hosted on Streamlit Community Cloud) |
| LLM | Google Gemini (needs a Gemini API key) |
| Weather | Open-Meteo |
| Distance | OSRM |
| Testing | pytest |

## How to run

```bash
pip install -r requirements.txt
streamlit run app.py     # web app
python main.py           # chat in the terminal
python -m pytest -q      # tests (work offline)
```

There are 15 tests for reading requests and 3 for behaviour.

**API key:** the app uses Google Gemini, so add your own Gemini API key. On Streamlit Cloud, keep it in **Secrets** and never put it in the code. The tests cover the simple text rules (regex).

## How it works

1. **Read** your request.
2. **Reject** it if the place is not supported or the trip cannot work.
3. **Ask** for any important detail that is missing.
4. **Check** the budget. If even the cheapest trip costs too much, it refuses.
5. **Build** the plan and **price** it.
6. If it is too expensive, **try cheaper options**: saver choices first, then free sights. If it still does not fit, it tells you.
7. **Write** the final plan.

When you ask to redo a day, it replans only that day.

```
START ─┬─ replan ─────────────────────────────────────── write
       └─ read ─┬─ reject (unsupported / unworkable)
                ├─ ask (detail missing; continues after your reply)
                └─ check ─┬─ refuse (cheapest trip is over budget)
                          └─ build → price ─┬─ write
                                 ↑          ├─ cheaper ───────┐
                                 │          └─ too_expensive  │
                                 └────────────────────────────┘
```

## Where the data comes from

| Information | Source |
|---|---|
| Weather | Open-Meteo (live). For dates too far ahead, it uses last year's data and says so |
| Distance | OSRM public server (live) |
| Places | Fixed list written by hand (`planner/data.py`) |
| Costs | Fixed estimates written by hand, **not real prices** |

## When it asks and when it assumes

It **asks** when a wrong guess would change the trip or its cost:

- Destination
- Number of days
- Budget
- Number of travellers

It **assumes, and tells you,** when the guess is easy to correct:

- Start date: one week from today
- Pace: easy, if parents or elders are travelling
- Budget: does not include travel to and from the destination

Examples:

- "With my parents" means 3 people.
- "I", with no one else mentioned, means 1 person.
- "With friends" or "family" gives no number, so it asks.

All missing details are asked in one question. After two tries, it stops instead of guessing. If a trip is clearly impossible (such as 3 places in 2 days), it says so without asking anything.

## If a live service fails

| Problem | What happens |
|---|---|
| Weather | Retries once, then plans without it. Affected places are marked as unverified |
| Distance | Uses straight-line distance × 1.4 and labels it |
| Places | Leaves that day free |
| Costs | Makes no plan, because the budget cannot be checked |

To test this:

```bash
FAIL_TOOLS=weather,distance python main.py
```

On Windows PowerShell:

```powershell
$env:FAIL_TOOLS="weather,distance"; python main.py
```

## Budget example

First test request: 3 people, 4 days, budget 25000, live services unavailable.

| Item | Calculation | Cost |
|---|---|---|
| Stay (saver) | 2 rooms × 1100 × 3 nights | 6600 |
| Food | 3 people × 350 × 4 days | 4200 |
| Local auto, days 1–2 | 800 × 2 | 1600 |
| Car, days 3–4 | 2 × max(2000, 68 km × 18) | 4000 |
| Entry fees | 3 × 1260 | 3780 |
| Subtotal | | 20180 |
| Extra 10% for safety | | 2018 |
| **Total** | | **22198** |

This is 2802 under budget. The 68 km is an estimate, so the live distance may differ.

## Limits

- One destination per plan.
- A month name such as "in December" is not read as a date. Use `YYYY-MM-DD`.
- "Impossible" means impossible with the app's fixed data, not necessarily in real life.
