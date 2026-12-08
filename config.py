import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")

DB_PATH = os.getenv("DB_PATH", "data/recall.db")
CHROMA_PATH = os.getenv("CHROMA_PATH", "data/chroma")
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
NLI_MODEL = os.getenv("NLI_MODEL", "cross-encoder/nli-deberta-v3-small")

# Policy thresholds (tune later)
SIM_THRESHOLD = 0.75          # candidate is "related"
CONTRADICTION_THRESHOLD = 0.9 # NLI says it conflicts
FORGET_AFTER_DAYS = 90        # unused + low confidence
TEMP_FACT_TTL_DAYS = 7        # "busy this week"

Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    import chromadb, mcp, openai
    from sentence_transformers import SentenceTransformer, CrossEncoder

    assert LLM_API_KEY, "LLM_API_KEY missing in .env"
    SentenceTransformer(EMBED_MODEL)
    CrossEncoder(NLI_MODEL)
    client = openai.OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
    r = client.chat.completions.create(
        model=LLM_MODEL, messages=[{"role": "user", "content": "Say OK"}], max_tokens=200
    )
    print("All good:", r.choices[0].message.content)