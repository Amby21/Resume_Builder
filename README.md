# Truthful Tailor

Turns a job posting into CV bullets, where every claim traces to a verified fact.

## How it flows
job posting -> extract requirements -> judge each requirement against your facts
-> write one bullet per supported requirement -> judge the bullet again
-> you approve, edit or reject -> approved bullets

## What each file does

| File | One line |
|---|---|
| facts.jsonl | Your verified facts (the only source of truth) |
| claims_gold.jsonl | 15 claims with answers you labelled by hand, for testing the judge |
| extractor.py | Reads a job posting, returns a checked list of requirements |
| judge.py | Compares one line to your facts: supported, partial or unsupported |
| guards.py | Rejects bad judge answers (wrong shape, invented fact ids) |
| writer.py | Writes one CV bullet from the facts the judge found |
| approve.py | Shows each bullet for your approve, edit or reject; logs the decision |
| pipeline.py | Runs the whole flow, from job posting to approved bullets |
| pg_db.py | All database work: load facts, vectors, search, logs |
| embed_facts.py | Turns text into vectors using Azure |
| judge_exam.py | Runs the judge on the 15 labelled claims and scores it |
| check_gate.py | Pass or fail on the exam; used by CI |
| test_guard.py | Tests the guards with fake answers; no model calls |
| api.py | Web door: POST /check runs the judge |
| claim-platform/ | Docker setup and schema.sql for Postgres |
| .github/workflows/ | ci.yml tests every push; exam.yml runs the exam on a button |

## How to run

One-time setup:
1. Start the database: `cd claim-platform && docker compose up -d`
2. In `Resume_Builder`: `source .venv/bin/activate`
3. Sign in to Azure: `az login`
4. Make sure `.env` has `DATABASE_URL` and `CONTENTUNDERSTANDING_ENDPOINT`
   (never commit `.env`).

Tailor a job posting:
1. Paste the posting text into `sample_job.txt`
2. `python3 pipeline.py`
3. Approve, edit or reject each bullet when asked

Check that the judge still works (run after any change to judge or prompts):
`python3 check_gate.py`  (needs 8 of 8 false claims caught)

Tests with no model calls: `python3 test_guard.py`

## Known limits
- The judge is strict: a requirement with several parts often comes out "partial".
- Only as good as your facts. A gap means no verified fact covers it, not that
  you lack the skill.
- Verdicts can change slightly between runs, so a person approves the final bullets.