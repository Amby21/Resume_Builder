import json
from facts import load_facts
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI
# from azure.search.documents.models import VectorizedQuery
# from azure.search.documents import SearchClient
import os
# from embed_facts import embed_all
from dotenv import load_dotenv
load_dotenv()

EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-5-mini"
SEARCH_MODE = "hybrid"
token_provider = get_bearer_token_provider(DefaultAzureCredential(),"https://cognitiveservices.azure.com/.default")
client = AzureOpenAI(azure_ad_token_provider=token_provider,
                     azure_endpoint=os.environ["CONTENTUNDERSTANDING_ENDPOINT"],
                     api_version = "2024-10-21")

def embed_all(facts):
    embed_text = [fact['text'] for fact in facts]
    resp = client.embeddings.create(model=EMBED_MODEL,input=embed_text)
    # fail closed: check BEFORE attaching, so no fact gets a wrong vector
    if len(resp.data) != len(facts):
        raise ValueError(f"Embedding and facts mismatch: {len(resp.data)} vectors for {len(facts)} facts")
    for fact, item in zip(facts,resp.data):
        fact['embedding'] = item.embedding
    return facts

if __name__ == "__main__":
    facts = load_facts('facts.jsonl')
    facts_vec = embed_all(facts)
    count = 0
    with open("fact_vectors.json",'w') as f:
        for fact_vec in facts_vec:
            f.write(json.dumps(fact_vec)+ "\n")
            count +=1
    print(f"Number of facts saved: {count}")
    
