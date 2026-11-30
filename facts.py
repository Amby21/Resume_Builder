import json

def load_facts(path):
    facts = []
    with open(path,'r',encoding='utf-8') as file:
        for line in file:
            if line.strip():
                fact = json.loads(line)
                facts.append(fact)
            else:
                continue
    return facts

if __name__ == "__main__":
    facts = load_facts('facts.jsonl')
    print(f"There are total {len(facts)} facts. ")
