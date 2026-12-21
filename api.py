from fastapi import FastAPI,Depends,Request
from pydantic import BaseModel, Field
from typing import Literal
from contextlib import asynccontextmanager

from judge import judge, PROMPT_VERSION
from pg_db import connect, start_run, log_check

K=5
MODEL = "gpt-6-luna"

@asynccontextmanager
async def lifespan(app = FastAPI):
    conn = connect()
    try: 
        app.state.run_id = start_run(conn,"live",MODEL, K, PROMPT_VERSION)
    finally:
        conn.close()
    yield
app = FastAPI(title="Claim Check",lifespan=lifespan)


class CheckRequest(BaseModel):
    claim: str = Field(min_length=1,max_length=500)

class CheckResponse(BaseModel):
    check_id: int
    verdict: Literal["supported","partial","unsupported"]
    evidence: list[str]
    unsupported_parts: list[str]
    valid: bool

def get_conn():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()

@app.post("/check", response_model=CheckResponse)
def check(req: CheckRequest, request: Request, conn = Depends(get_conn)):
    result = judge(conn, req.claim, k=K, model=MODEL)
    check_id = log_check(conn, request.app.state.run_id, req.claim, result)
    answer = result["answer"]
    return CheckResponse(
        check_id=check_id,
        verdict=answer["verdict"],
        evidence=answer.get("evidence", []),
        unsupported_parts=answer.get("unsupported_parts", []),
        valid=bool(answer["valid"]),
    )