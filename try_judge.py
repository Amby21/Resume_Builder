from judge import judge

for model in ["gpt-6-luna", "no-such-model"]:
    r = judge("Developed a Salesforce CRM across 14 hospitals", k=5, model=model)
    print("asked for     :", model)
    print("served by     :", r["served_model"])
    print("verdict       :", r["answer"]["verdict"])
    print("tokens in/out :", r["prompt_tokens"], r["completion_tokens"], "reasoning", r["reasoning_tokens"])
    print("seconds       :", r["seconds"])
    print("shown         :", r["shown"])
    print()