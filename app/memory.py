import os
import uuid

try:
    import chromadb
except ImportError:
    chromadb = None

def _col():
    if chromadb is None:
        raise RuntimeError("ChromaDB is disabled in the free deployment.")
    c = chromadb.HttpClient(host=os.getenv("CHROMA_HOST", "chroma"), port=8000)
    return c.get_or_create_collection("agent_memory")

def recall(text, n=3):
    try:
        col = _col()
        total = col.count()
        if total == 0:
            return []
        r = col.query(query_texts=[text], n_results=min(n, total))
        return r["documents"][0]
    except Exception:
        return []

def remember(text):
    try:
        _col().add(documents=[text], ids=[str(uuid.uuid4())])
    except Exception:
        pass
