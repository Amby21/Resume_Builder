CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS facts (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    source TEXT,
    verified BOOLEAN,
    embedding vector(1536)
);
CREATE TABLE IF NOT EXISTS runs (
    run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('test','live')),
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    model TEXT NOT NULL,
    k INTEGER NOT NULL,
    prompt_version TEXT NOT NULL,
    job_title TEXT
);
CREATE TABLE IF NOT EXISTS claim_checks (
    check_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id BIGINT NOT NULL REFERENCES runs(run_id),
    claim TEXT NOT NULL,
    label TEXT,
    verdict TEXT NOT NULL CHECK (verdict IN ('supported','partial','unsupported')),
    correct BOOLEAN,
    valid BOOLEAN NOT NULL,
    served_model TEXT,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    reasoning_tokens INTEGER,
    cost_usd NUMERIC,
    seconds DOUBLE PRECISION
);
CREATE TABLE IF NOT EXISTS shown_facts (
    check_id BIGINT NOT NULL REFERENCES claim_checks(check_id),
    fact_id TEXT NOT NULL REFERENCES facts(id),
    PRIMARY KEY (check_id, fact_id)
);
CREATE TABLE IF NOT EXISTS approvals (
  approval_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  requirement text NOT NULL,
  bullet      text NOT NULL,
  fact_ids    text[] NOT NULL,
  decision    text NOT NULL CHECK (decision IN ('approved', 'edited', 'rejected')),
  final_text  text,
  decided_at  timestamptz NOT NULL DEFAULT now()
);