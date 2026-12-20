from facts import load_facts
from judge import judge, PROMPT_VERSION
import sys
from db import connect,sync_facts,start_run,log_check
from pg_db import connect as pg_connect

def yn(value):
    return "yes" if value else "NO"

def run(model,k):
    conn,curr = connect()
    conn_pg = pg_connect()
    try:
        #LOAD THE FACTS IN DB
        fact_values = sync_facts(conn)
        print(f"{fact_values} facts loaded")

        # LOG THE RUN
        run_id = start_run(conn, curr, 'test', model, k, PROMPT_VERSION, job_title=None)

        gold = load_facts("claims_gold.jsonl")

        rows = []
        for item in gold:
            r = judge(conn_pg,item["claim"],k=k,model=model)
            predicted = r['answer']['verdict']
            correct = predicted == item['label']
            retrieval_ok = set(item["evidence"]).issubset(r["shown"])

            #LOG THE RESULTS INTO A DB
            log_check(conn,run_id,item['claim'],r,item['label'])
            rows.append({
                "claim": item["claim"],
                "label": item["label"],
                "valid": r["answer"]["valid"],
                "predicted": predicted,
                "correct": correct,
                "retrieval_ok": retrieval_ok,
            })
        print(f"Guard rejections:                    {sum(not row['valid'] for row in rows)}/{len(rows)}")
        print(f"Run ID: {run_id}")
    
    finally:

        conn.close()
        conn_pg.close()
    return rows
if __name__ == "__main__":
    model = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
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
    print(f"Verdict correct:                     {sum(row['correct'] for row in rows)}/{len(rows)}")
    print(f"Non-supported claims flagged:        {caught}/{len(should_flag)}   (a miss = invented claim got through)")
    print(f"Supported claims wrongly flagged:    {wrongly}/{len(supported)}")
    print(f"Retrieval had the evidence:          {sum(row['retrieval_ok'] for row in rows)}/{len(rows)}")
    