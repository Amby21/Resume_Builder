import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from facts import load_facts

load_dotenv()

# schema.sql sits in claim-platform/, next to this file's folder.
SCHEMA_PATH = Path(__file__).parent / "claim-platform" / "schema.sql"


def connect():
    """Open a Postgres connection."""
    return psycopg.connect(os.environ["DATABASE_URL"])


def init_schema(conn):
    """Create the extension and tables if missing. Safe to re-run (IF NOT EXISTS)."""
    sql = SCHEMA_PATH.read_text()      # the whole file as one string
    with conn.transaction():           # commit if all succeed, roll back if any fails
        conn.execute(sql)              # several statements at once: allowed with no parameters


FACTS_PATH = Path(__file__).parent / "facts.jsonl"


def sync_facts(conn, path=FACTS_PATH):
    """Upsert facts: new ids are inserted, existing ids are updated. Leaves `embedding` alone."""
    facts = load_facts(path)
    # verified stays True/False: the column is BOOLEAN now, so no int()
    values = [(fact["id"], fact["text"], fact["source"], fact["verified"]) for fact in facts]

    with conn.transaction():
        with conn.cursor() as cur:     # psycopg 3: executemany lives on the cursor
            cur.executemany(
                """INSERT INTO facts (id, text, source, verified)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    text = EXCLUDED.text,
                    source = EXCLUDED.source,
                    verified = EXCLUDED.verified""",
                values,
            )
    return len(values)


if __name__ == "__main__":
    with connect() as conn:            # closes the connection at the end
        init_schema(conn)
        print("schema ready")
        n = sync_facts(conn)
        print(f"synced {n} facts")
