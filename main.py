import re, uuid
from planner.graph import make_graph

def main():
    app, thread = make_graph(), str(uuid.uuid4())
    print("Describe your trip. 'redo day N' replans one day, 'new' starts over, 'quit' exits.")
    while (text := input("\n> ").strip()) != "quit":
        if text == "new":
            thread = str(uuid.uuid4())
            continue
        if not text:
            continue
        m = re.fullmatch(r"(?:redo|reject) day (\d+)", text.lower())
        update = {"reject_day": int(m[1]) if m else 0, "message": text}
        result = app.invoke(update, {"configurable": {"thread_id": thread}})
        print(result["reply"])

if __name__ == "__main__":
    main()
