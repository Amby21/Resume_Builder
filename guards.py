ALLOWED = {"supported", "partial", "unsupported"}

def fail(reason):
    return {
        "verdict": "unsupported",
        "evidence": [],
        "unsupported_parts": ["guard: " + reason],
        "valid": False,
        "reason": reason,
    }

def validate(answer,shown):
    #RULE1: answer must be dict:
    if not isinstance(answer, dict):
        return _fail("answer is not a JSON object")
    if "verdict" not in answer or "unsupported_parts" not in answer or "evidence" not in answer:
        return _fail("answer doesnt have all the required keys.")
    if answer['verdict'] not in ALLOWED:
        return _fail("Verdict label doensnt match the allowed values")
    
    if not (isinstance(answer['evidence'], list) and isinstance(answer['unsupported_parts'], list)):
        return _fail("evidence and unsupported_parts must be lists")

    if any(e not in shown for e in answer['evidence']):
        return _fail("cited an id that was not shown")
    
    # rule 6: a "supported" verdict must have non-empty evidence
    if answer['verdict'] == 'supported' and not answer['evidence']:
        return _fail("supported with no evidence")
    # rule 7: a "supported" verdict must have an empty unsupported_parts
    if answer['verdict'] == 'supported' and answer['unsupported_parts']:
        return _fail("supported but lists unsupported parts")

    return {"verdict": answer["verdict"], "evidence": answer["evidence"],
        "unsupported_parts": answer["unsupported_parts"], "valid": True, "reason": ""}


        
