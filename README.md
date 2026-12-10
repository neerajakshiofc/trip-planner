Live Demo: https://trip-planner-knkupj2guer3nk5yuendim.streamlit.app/

# Trip planner agent (LangGraph)

    pip install -r requirements.txt
    python main.py          # chat; "redo day 2" replans one day
    python -m pytest -q     # 15 request tests + 3 behaviour tests, offline

Optional: set `ANTHROPIC_API_KEY` to parse requests with Claude (`PLANNER_MODEL` overrides the model).
Without it, regex rules are used. The tests cover only the rules.

## Graph

    START ─┬─ replan ─────────────────────────────────────── write
           └─ read ─┬─ reject (unsupported / unworkable)
                    ├─ ask (blocking field missing; resumes on your reply)
                    └─ check ─┬─ refuse (cheapest trip exceeds budget)
                              └─ build → price ─┬─ write
                                     ↑          ├─ cheaper (saver, then free sights) ┐
                                     │          └─ too_expensive                    │
                                     └──────────────────────────────────────────────┘

## Tools
| Tool | Source |
|---|---|
| Weather | Open-Meteo, live (last year's data beyond the forecast window, labelled) |
| Distance | OSRM public server, live |
| Places | **Static**, hand-built (`planner/data.py`) |
| Costs | **Static**, hand-built estimates, not real prices |

## When does it ask, and when does it assume?
**Ask** when a wrong guess would change whether the trip works or what it costs:
destination, number of days, budget, number of travellers.
**Assume, and say so,** when a default is cheap to correct: start date (a week from today),
easy pace if parents or elders travel, budget excludes travel to and from the destination.

- "With my parents" means 3 people. "With friends" or "family" has no count, so it asks.
- "I" with no companion mentioned means 1 person.
- All missing fields go in one question. After two rounds it stops instead of guessing.
- Impossibility that needs no more information (unsupported place, 3 places in 2 days) is refused before asking.

## What happens when the weather tool is down?
It retries once, then plans without weather. Each affected base is marked unverified and no
rain-based choice is claimed. Distance failure falls back to straight-line x 1.4, labelled.
Places failure leaves the day free. Cost failure means no plan, because the budget can't be checked.
Try it: `FAIL_TOOLS=weather,distance python main.py`

## Budget arithmetic (first test request, live tools unavailable)
    Stay (saver): 2 rooms x 1100 x 3 nights      =  6600
    Food: 3 people x 350 x 4 days                =  4200
    Local auto, days 1-2: 800 x 2                =  1600
    Car, days 3-4: 2 x max(2000, 68 km x 18)     =  4000
    Entry fees: 3 x 1260                         =  3780
    Subtotal                                     = 20180
    10% buffer                                   =  2018
    TOTAL                                        = 22198   (2802 under 25000)
The 68 km is the fallback estimate; a live OSRM distance may differ.

## Limits
- Kerala, Goa, Rajasthan, Switzerland only; one destination per plan; 1-14 days.
- A month ("in December") is not turned into a date. Give YYYY-MM-DD for specific dates.
- "Impossible" means impossible under the static table, not in the real world.
