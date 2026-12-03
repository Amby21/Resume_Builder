from facts import load_facts
from judge import judge
import sys

def yn(value):
    return "yes" if value else "NO"

def run(model,k):
    gold = load_facts("claims_gold.jsonl")
    rows = []
    for item in gold:
        r = judge(item["claim"],k=k,model='gpt-5-mini')
        predicted = r['answer']['verdict']
        correct = predicted == item['label']
        retrieval_ok = set(item["evidence"]).issubset(r["shown"])
        rows.append({
            "claim": item["claim"],
            "label": item["label"],
            "valid": r["answer"]["valid"],
            "predicted": predicted,
            "correct": predicted == item["label"],
            "retrieval_ok": set(item["evidence"]).issubset(r["shown"]),
        })
        print(f"Guard rejections:                    {sum(not r['valid'] for r in rows)}/{len(rows)}")
    return rows
if __name__ == "__main__":
    model = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    rows = run(model, k)
    print(f"judge model: {model}")
    print("right  found  label        predicted    claim")
    for row in rows:
        print(f"{yn(row['correct']):6} {yn(row['retrieval_ok']):6} "
              f"{row['label']:12} {row['predicted']:12} {row['claim']}")

    should_flag = [r for r in rows if r["label"] != "supported"]
    supported = [r for r in rows if r["label"] == "supported"]
    caught = sum(1 for r in should_flag if r["predicted"] != "supported")
    wrongly = sum(1 for r in supported if r["predicted"] != "supported")

    print()
    print(f"Verdict correct:                     {sum(r['correct'] for r in rows)}/{len(rows)}")
    print(f"Non-supported claims flagged:        {caught}/{len(should_flag)}   (a miss = invented claim got through)")
    print(f"Supported claims wrongly flagged:    {wrongly}/{len(supported)}")
    print(f"Retrieval had the evidence:          {sum(r['retrieval_ok'] for r in rows)}/{len(rows)}")