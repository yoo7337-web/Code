"""로컬 벡터 저장소 — Chroma (파일 영속). 데이터는 외부로 나가지 않는다."""

import os
import uuid

from embedder import embed_query, embed_texts

_DEFAULT_DIR = os.getenv("INDEX_DIR", "data/index")
_client = None


def _get_collection(name: str = "standards"):
    global _client
    if _client is None:
        try:
            import chromadb
        except ImportError as e:
            raise RuntimeError("chromadb가 필요합니다: pip install chromadb") from e
        _client = chromadb.PersistentClient(path=_DEFAULT_DIR)
    return _client.get_or_create_collection(
        name, metadata={"hnsw:space": "cosine"}
    )


def add_chunks(chunks: list[dict], collection: str = "standards") -> int:
    if not chunks:
        return 0
    col = _get_collection(collection)
    documents = [c["text"] for c in chunks]
    embeddings = embed_texts(documents)
    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [
        {"source": c.get("source", ""), "location": c.get("location", "")}
        for c in chunks
    ]
    col.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
    return len(chunks)


def search(query: str, k: int = 5, collection: str = "standards") -> list[dict]:
    col = _get_collection(collection)
    res = col.query(query_embeddings=[embed_query(query)], n_results=k)
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]
    out = []
    for doc, meta, dist in zip(docs, metas, dists):
        out.append({
            "text": doc,
            "source": (meta or {}).get("source", ""),
            "location": (meta or {}).get("location", ""),
            "score": 1 - dist,
        })
    return out


def stats(collection: str = "standards") -> dict:
    return {"count": _get_collection(collection).count()}
