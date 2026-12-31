import os
from pathlib import Path
from embed_facts import embed_all
import psycopg
from dotenv import load_dotenv

from facts import load_facts
from openai import AzureOpenAI
# from azure.search.documents.models import VectorizedQuery
# from azure.search.documents import SearchClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
load_dotenv()

# schema.sql sits in claim-platform/, next to this file's folder.
SCHEMA_PATH = Path(__file__).parent / "claim-platform" / "schema.sql"
EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-5-mini"
SEARCH_MODE = "hybrid"
token_provider = get_bearer_token_provider(DefaultAzureCredential(),"https://cognitiveservices.azure.com/.default")
client = AzureOpenAI(azure_ad_token_provider=token_provider,
                     azure_endpoint=os.environ["CONTENTUNDERSTANDING_ENDPOINT"],
                     api_version = "2024-10-21")


PRICES = {
    # per 1M tokens: (input, output). Foundry cards as per Nov 2026
    "gpt-5-mini":(0.25,2.00),
    "gpt-6-luna":(0.10,0.50),
}
def connect():
    """Open a Postgres connection."""
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)


def init_schema(conn):
    """Create the extension and tables if missing. Safe to re-run (IF NOT EXISTS)."""
    sql = SCHEMA_PATH.read_text()      # the whole file as one string
    with conn.transaction():           # commit if all succeed, roll back if any fails
        conn.execute(sql)              # several statements at once: allowed with no parameters


FACTS_PATH = Path(__file__).parent / "facts.jsonl"

def start_run(conn, kind, model, k, prompt_version, job_title=None):
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO runs (kind, model, k, prompt_version, job_title)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING run_id
                """,
                (kind, model, k, prompt_version, job_title),
            )
            run_id = cur.fetchone()[0]
    return run_id
def cost_usd(served_model,prompt_tokens,completion_tokens):
    if prompt_tokens is None or completion_tokens is None:
        return None
    else:
        matches = [k for k in PRICES if served_model.startswith(k)]
        if not matches:
            return None   # or return 0.0 / log a warning
        key = max(matches, key=len)                           
        in_price,out_price = PRICES[key]
    return prompt_tokens * in_price / 1_000_000 + completion_tokens * out_price / 1_000_000



def log_check(conn, run_id, claim, result, label=None):
    verdict = result["answer"]["verdict"]
    valid = bool(result["answer"]["valid"])
    correct = None if label is None else verdict == label
    cost = cost_usd(result["served_model"], result["prompt_tokens"],
                    result["completion_tokens"])

    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO claim_checks
                  (run_id, claim, label, verdict, correct, valid, served_model,
                   prompt_tokens, completion_tokens, reasoning_tokens, cost_usd, seconds)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING check_id
                """,
                (run_id, claim, label, verdict, correct, valid,
                 result["served_model"], result["prompt_tokens"],
                 result["completion_tokens"], result["reasoning_tokens"],
                 cost, result["seconds"]),
            )
            check_id = cur.fetchone()[0]

            cur.executemany(
                "INSERT INTO shown_facts (check_id, fact_id) VALUES (%s, %s)",
                [(check_id, fact_id) for fact_id in result["shown"]],
            )
    return check_id

def sync_facts(conn, path=FACTS_PATH):
    """Upsert facts: new ids are inserted, existing ids are updated.
    If a fact's text changed, its embedding is reset to NULL so embed_missing redoes it."""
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
                    verified = EXCLUDED.verified,
                    -- facts.text is the OLD text, EXCLUDED.text the NEW one
                    embedding = CASE
                        WHEN facts.text IS DISTINCT FROM EXCLUDED.text THEN NULL
                        ELSE facts.embedding
                    END""",
                values,
            )
    return len(values)

def embed_missing(conn):
    """Embed only facts whose embedding is NULL. Returns how many were embedded."""
    # IS NULL, not = NULL: comparing anything with NULL gives "unknown", never true
    rows = conn.execute(
        "SELECT id, text FROM facts WHERE embedding IS NULL ORDER BY id"
    ).fetchall()                       # list of (id, text) tuples
    if not rows:
        return 0                      

    # embed_all expects dicts with a "text" key, so convert the tuples
    facts = embed_all([{"id": fact_id, "text": text} for fact_id, text in rows])

    # order must match the SQL: embedding first (%s::vector), then id
    values = [(fact["embedding"], fact["id"]) for fact in facts]
    with conn.transaction():
        with conn.cursor() as cur:
            cur.executemany(
                "UPDATE facts SET embedding = %s::vector WHERE id = %s",
                values,
            )
    return len(values)


def similarity(conn, question,k=3):
    vec = embed_all([{"text": question}])[0]["embedding"]
    q = str(vec)
    with conn.cursor() as cur:     
        values = cur.execute(
           """
            SELECT id, text, source, 1 - (embedding <=> %s::vector) AS score
            FROM facts
            WHERE verified AND embedding IS NOT NULL
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,(q, q, k),
        )
        rows = cur.fetchall()
    return [
        (float(score), {"id": fid, "text": text, "source": source})
        for fid, text, source, score in rows
    ]
def log_approval(conn, requirement, bullet, fact_ids, decision, final_text=None):
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO approvals
                   (requirement, bullet, fact_ids, decision, final_text)
                   VALUES (%s, %s, %s, %s, %s)
                   RETURNING approval_id""",
                (requirement, bullet, fact_ids, decision, final_text),
            )
            approval_id = cur.fetchone()[0]
    return approval_id

if __name__ == "__main__":
    with connect() as conn:            # closes the connection at the end
        init_schema(conn)
        print("schema ready")
        n = sync_facts(conn)
        print(f"synced {n} facts")
        e = embed_missing(conn)
        print(f"embedded {e} facts")
