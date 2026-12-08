DROP TABLE IF EXISTS shown_facts;
DROP TABLE IF EXISTS claim_checks;
DROP TABLE IF EXISTS runs;
DROP TABLE IF EXISTS facts;

PRAGMA foreign_keys = ON;
CREATE TABLE facts (id TEXT PRIMARY KEY AUTOINCREMENT NOT NULL, text TEXT NOT NULL, source TEXT, verified INTEGER CHECK (0,1);
CREATE TABLE runs (run_id INTEGER PRIMARY KEY,kind TEXT, started_at DATE, model TEXT NOT NULL, k INTEGER NOT NULL ,prompt_version NOT NULL, job_title NULL);
CREATE TABLE claim_checks(check_id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER NOT NULL, claim TEXT NOT NULL, label TEXT NULL, verdict TEXT, correct INTEGER NULL, valid INTEGER CHECK (0,1) NOT NULL, served_model TEXT NOT NULL, prompt_tokens INTEGER, completion_tokens INTEGER, reasoning_tokens INTEGER, cost_usd FLOAT, seconds FLOAT);
CREATE TABLE shown_facts(check_id INTEGER, fact_id INTEGER);