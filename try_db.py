import sqlite3
from db import connect, start_run, log_check

conn, curr = connect(":memory:")

conn.executemany(
    "INSERT INTO facts (id,text,source,verified) VALUES (?,?,?,?)",
    [("f1","Built a RAG pipeline","resume",1),("f2","Led a team of 4","resume",1)],)
run_id = start_run(conn, curr, "test","gpt-5-mini",5,"v1")

ok = {
    "answer":{"verdict":"supported", "valid": True},
    "shown":["f1","f2"],
    "served_model": "gpt-5-mini-2025-08-07",
    "prompt_tokens": 1000,
    "completion_tokens": 500,
    "reasoning_tokens": 200,
    "seconds": 1.2,
}
id1 = log_check(conn, run_id,"Built RAG systems", ok, label="supported")
failed = {
    "answer": {"verdict": "unsupported", "valid": False},
    "shown": [],
    "served_model": None,
    "prompt_tokens": None,
    "completion_tokens": None,
    "reasoning_tokens": None,
    "seconds": 0.3,
}
id2 = log_check(conn, run_id, "Managed 50 people", failed) 

try:
    log_check(conn, run_id, "bad", {"served_model": "gpt-5-mini"})
    print("FAIL: expected KeyError")
except KeyError as e:
    print("OK: missing required key raised KeyError:", e)

rows = conn.execute("SELECT check_id, label, verdict, correct, valid, served_model,prompt_tokens,cost_usd,seconds FROM claim_checks").fetchall()
for r in rows:
    print(r)

shown = conn.execute("SELECT * FROM shown_facts ORDER BY check_id").fetchall()
print("shown facts:", shown)
