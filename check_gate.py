# check_gate.py
# Runs the exam and exits with code 1 (red) if the gate conditions fail.
import sys
from judge_exam import run

rows = run("gpt-6-luna", 5)   # list of 15 dicts, one per claim

# Two lists, split by the human label
should_flag = [r for r in rows if r["label"] != "supported"]   # partial or unsupported
supported   = [r for r in rows if r["label"] == "supported"]

# Count what the judge did
caught  = sum(1 for r in should_flag if r["predicted"] != "supported")  # correctly flagged
wrongly = sum(1 for r in supported   if r["predicted"] != "supported")  # wrongly flagged

print(f"Caught {caught} of {len(should_flag)} claims that should be flagged")
print(f"Wrongly flagged {wrongly} of {len(supported)} supported claims")

# The gate: catch all of them, allow at most 1 wrong flag
if caught < len(should_flag) or wrongly > 1:
    print("GATE FAILED")
    sys.exit(1)

print("GATE PASSED")
