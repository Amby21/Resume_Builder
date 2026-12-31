from pg_db import log_approval,connect
from judge import judge

def ask_choice():
    while True:
        ans = input("[a]pprove [e]dit [r]eject").strip().lower()
        if ans in ("a","e","r"):
            return ans
        print("Please type a,e,or r")

def ask_edit(conn):
    while True:
        new_text = input("New text (x to cancel): ").strip()
        if not new_text:
            print("Text cannot be empty")
            continue
        if new_text.lower() =='x':
            return None
        res = judge(conn, new_text, k=5, model="gpt-6-luna")
        ans = res["answer"]
        if not ans['valid']:
            print("Judge failed:", ans["reason"], "- try again.")
            continue
        if ans["verdict"] != "supported":
            print("Not fully supported by your facts. Missing:", ans["unsupported_parts"])
            continue
        return new_text, ans["evidence"]


def review(conn, items):
    final = []
    for item in items:
        print("\n" + "=" * 70)
        print("REQUIREMENT:", item["requirement"])
        print("BULLET:     ", item["bullet"])
        print("EVIDENCE:")
        for f in item["facts"]:
            print(f"   [{f['id']}] {f['text']}")

        while True:
            choice = ask_choice()
            fact_ids = item["fact_ids"]
            if choice == "a":
                decision, text = "approved", item["bullet"]
            elif choice == "r":
                decision, text = "rejected", None
            else:
                edited = ask_edit(conn)
                if edited is None:
                    continue                      # cancelled: ask again
                text, fact_ids = edited
                decision = "edited"
            break

        log_approval(conn, item["requirement"], item["bullet"], fact_ids,
                     decision, text if decision == "edited" else None)
        if text and text not in final:            # skip rejected and duplicates
            final.append(text)
    return final


if __name__ == "__main__":
    conn = connect()
    try:
        demo = [{
            "requirement": "DEMO requirement",
            "bullet": "Managed the engineering backlog and sprint planning.",
            "fact_ids": ["F003"],
            "facts": [{"id": "F003", "text": "At Max Healthcare, managed requirements, "
                       "the engineering backlog, sprint planning and releases over "
                       "more than three years."}],
        }]
        print("FINAL:", review(conn, demo))
    finally:
        conn.execute("DELETE FROM approvals WHERE requirement = 'DEMO requirement'")
        conn.close()