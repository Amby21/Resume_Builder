import math
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI
from azure.search.documents.models import VectorizedQuery
from azure.search.documents import SearchClient
import os
import json
from dotenv import load_dotenv
load_dotenv()
from pathlib import Path

with open(Path(__file__).parent / 'fact_vectors.json') as f:
    facts = [json.loads(line) for line in f if line.strip()]
EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-5-mini"
SEARCH_MODE = "hybrid"
token_provider = get_bearer_token_provider(DefaultAzureCredential(),"https://cognitiveservices.azure.com/.default")
client = AzureOpenAI(azure_ad_token_provider=token_provider,
                     azure_endpoint=os.environ["CONTENTUNDERSTANDING_ENDPOINT"],
                     api_version = "2024-10-21")

def cosine(a,b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))

def similarity(question,k=3):
    q = client.embeddings.create(model=EMBED_MODEL,input = question).data[0].embedding
    scored = [(cosine(q, fact["embedding"]), fact) for fact in facts if fact["verified"]]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:k]



