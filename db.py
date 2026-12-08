import sqlite3
from datetime import datetime, timezone
from facts import load_facts

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS facts (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    source TEXT,
    verified INTEGER CHECK (verified IN (0,1))
);
CREATE TABLE IF NOT EXISTS runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('test','live')),
    started_at TEXT,
    model TEXT NOT NULL,
    k INTEGER NOT NULL,
    prompt_version TEXT NOT NULL,
    job_title TEXT
);
CREATE TABLE IF NOT EXISTS claim_checks (
    check_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(run_id),
    claim TEXT NOT NULL,
    label TEXT,
    verdict TEXT NOT NULL CHECK (verdict IN ('supported','partial','unsupported')),
    correct INTEGER CHECK (correct IN (0,1)),
    valid INTEGER NOT NULL CHECK (valid IN (0,1)),
    served_model TEXT,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    reasoning_tokens INTEGER,
    cost_usd REAL,
    seconds REAL
);
CREATE TABLE IF NOT EXISTS shown_facts (
    check_id INTEGER NOT NULL REFERENCES claim_checks(check_id),
    fact_id TEXT NOT NULL REFERENCES facts(id),
    PRIMARY KEY (check_id, fact_id)
);
"""
PRICES = {
    # per 1M tokens: (input, output). Foundry cards as per Nov 2026
    "gpt-5-mini":(0.25,2.00),
    "gpt-6-luna":(0.10,0.50),
}

def connect(path="tailor.db"):
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.commit()
    return conn, conn.cursor()

def start_run(conn, curr, kind, model, k, prompt_version, job_title=None):
    curr_time = datetime.now(timezone.utc).isoformat(timespec="seconds")
    curr.execute(
        "INSERT INTO runs (kind, started_at, model, k, prompt_version, job_title) "
        "VALUES (?,?,?,?,?,?)",
        (kind, curr_time, model, k, prompt_version, job_title),
    )
    conn.commit()
    return curr.lastrowid


def sync_facts(path='facts.jsonl'):
    facts = load_facts(path)
    values = [(fact['id'], fact['text'], fact['source'], int(fact['verified'])) for fact in facts]

    conn, cur = connect()
    with conn:
        conn.executemany(
            """INSERT INTO facts (id, text, source, verified)
            VALUES (?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
            text = excluded.text,
            source = excluded.source,
            verified = excluded.verified""",values,
        )
    conn.close()
    return len(values)

def cost_usd(served_model,prompt_tokens,completion_tokens):
    if prompt_tokens is None or completion_tokens is None:
        return None
    else:
        matches = [k for k in PRICES if served_model.startswith(k)]
        if not matches:
            return None   # or return 0.0 / log a warning
        key = max(matches, key=len)                              # most specific prefix wins
        in_price,out_price = PRICES[key]
    return prompt_tokens * in_price / 1_000_000 + completion_tokens * out_price / 1_000_000

def log_check(conn, run_id, claim, result, label=None):
    response = result['answer']
    verdict = response['verdict']
    correct = int(label == verdict) if label is not None else None
    valid = int(response['valid'])
    served_model = result.get('served_model')
    prompt_tokens = result.get('prompt_tokens')
    completion_tokens = result.get('completion_tokens')
    reasoning_tokens = result.get('reasoning_tokens')
    cost = cost_usd(served_model, prompt_tokens, completion_tokens)
    seconds = result.get('seconds')
    with conn:
        cur = conn.execute(
            """INSERT INTO claim_checks (run_id, claim, label, verdict, correct, valid,
            served_model, prompt_tokens, completion_tokens, reasoning_tokens, cost_usd, seconds)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (run_id, claim, label, verdict, correct, valid, served_model,
             prompt_tokens, completion_tokens, reasoning_tokens, cost, seconds),
        )
        check_id = cur.lastrowid
        conn.executemany(
            "INSERT OR IGNORE INTO shown_facts (check_id, fact_id) VALUES (?,?)",
            [(check_id, fid) for fid in result.get('shown') or []],
        )
    return check_id

    

if __name__ == "__main__":
    print(f"Synced {sync_facts()} facts.")