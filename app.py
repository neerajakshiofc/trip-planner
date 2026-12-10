import csv, os, re, uuid
from datetime import datetime
import streamlit as st
from planner.graph import make_graph

FILE = "trips.csv"

def save_trip(request, result):
    p = result["prefs"]
    row = {"saved_at": datetime.now().isoformat(timespec="seconds"),
           "destination": p["destinations"][0], "days": p["days"], "travellers": p["travellers"],
           "budget": p["budget"], "total": result["total"], "request": request, "plan": result["reply"]}
    new = not os.path.exists(FILE)
    with open(FILE, "a", newline="", encoding="utf-8-sig" if new else "utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)

st.title("Trip Planner")
st.caption("Describe your trip, or type 'redo day 2' to replan a day.")

if "agent" not in st.session_state or st.sidebar.button("New trip"):
    st.session_state.agent = make_graph()
    st.session_state.thread = str(uuid.uuid4())
    st.session_state.chat = []

if text := st.chat_input("4 days in Kerala, budget 25000, with my parents"):
    m = re.fullmatch(r"(?:redo|reject) day (\d+)", text.strip().lower())
    result = st.session_state.agent.invoke(
        {"message": text, "reject_day": int(m[1]) if m else 0},
        {"configurable": {"thread_id": st.session_state.thread}},
    )
    st.session_state.chat += [("user", text), ("assistant", result["reply"])]
    if result["status"] == "planned":
        try:
            save_trip(text, result)
            st.toast("Trip saved")
        except OSError:
            st.warning("Could not save. Close trips.csv if it is open in Excel.")

for role, msg in st.session_state.chat:
    with st.chat_message(role):
        st.text(msg)

if os.path.exists(FILE):
    with open(FILE, "rb") as f:
        st.sidebar.download_button("Download saved trips", f.read(), FILE, "text/csv")