from guards import validate

SHOWN = ["F001", "F002", "F003"]


def check(name, answer, expect_valid, expect_verdict):
    out = validate(answer, SHOWN)
    ok = out["valid"] == expect_valid and out["verdict"] == expect_verdict
    print(("ok  " if ok else "FAIL"), name, "->", out["verdict"], "| valid:", out["valid"], "|", out["reason"])
    return ok


results = [
    check("good supported",
          {"verdict": "supported", "evidence": ["F001"], "unsupported_parts": []}, True, "supported"),
    check("good partial",
          {"verdict": "partial", "evidence": ["F001"], "unsupported_parts": ["200 hospitals"]}, True, "partial"),
    check("good unsupported",
          {"verdict": "unsupported", "evidence": [], "unsupported_parts": ["the whole claim"]}, True, "unsupported"),
    check("invented id",
          {"verdict": "supported", "evidence": ["F999"], "unsupported_parts": []}, False, "unsupported"),
    check("supported but no evidence",
          {"verdict": "supported", "evidence": [], "unsupported_parts": []}, False, "unsupported"),
    check("supported but lists unsupported parts",
          {"verdict": "supported", "evidence": ["F001"], "unsupported_parts": ["a number"]}, False, "unsupported"),
    check("verdict word not allowed",
          {"verdict": "mostly", "evidence": ["F001"], "unsupported_parts": []}, False, "unsupported"),
    check("missing key",
          {"verdict": "supported", "evidence": ["F001"]}, False, "unsupported"),
    check("not a dict at all",
          "supported", False, "unsupported"),
    check("evidence is not a list",
          {"verdict": "supported", "evidence": "F001", "unsupported_parts": []}, False, "unsupported"),
]
print()
print(f"{sum(results)}/{len(results)} passed")