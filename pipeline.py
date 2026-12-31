# pipeline.py
from extractor import extract
from writer import write_bullet
from pg_db import connect
from judge import judge
from approve import review


def run_pipeline(job_text, conn):
    job = extract(job_text)
    items = []                                    

    for r in job.requirements:
        print(f"\n[{r.kind}] {r.text}")
        res = judge(conn, "Has experience: " + r.text, k=5, model="gpt-6-luna")
        if not res["answer"]["valid"]:
            print("   JUDGE FAILED:", res["answer"]["reason"])
            continue
        verdict = res["answer"]["verdict"]
        if verdict == "unsupported":
            print("   GAP")
            continue

        ids = res["answer"]["evidence"]
        facts = [f for f in res["facts"] if f["id"] in ids]
        bullet = write_bullet(r.text, facts)
        if bullet is None:
            print("   GAP (facts do not address it)")
            continue

        check = judge(conn, bullet.text, k=5, model="gpt-6-luna")
        if check["answer"]["verdict"] != "supported":      # <- the second point
            print("   DROPPED (not fully supported):", check["answer"]["unsupported_parts"])
            continue

        print("   BULLET READY")
        items.append({                                       
            "requirement": r.text,
            "bullet": bullet.text,
            "fact_ids": bullet.fact_ids,
            "facts": facts,
        })

    return review(conn, items)                   


if __name__ == "__main__":
    with open("sample_job.txt", encoding="utf-8") as f:
        job_text = f.read()
    conn = connect()
    try:
        final = run_pipeline(job_text, conn)
        print("\n=== APPROVED BULLETS ===")
        for line in final:
            print("-", line)
    finally:
        conn.close()