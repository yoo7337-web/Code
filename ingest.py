"""문서 인제스천: 파싱 → 청킹 → 임베딩 → 벡터DB 저장."""

from chunking import chunk_sections
from parsers import load
from vectorstore import add_chunks


def index_file(path, collection: str = "standards") -> dict:
    sections = load(path)
    chunks = chunk_sections(sections)
    n = add_chunks(chunks, collection=collection)
    return {"file": str(path), "sections": len(sections), "chunks": n}


def index_files(paths, collection: str = "standards") -> list[dict]:
    results = []
    for p in paths:
        try:
            results.append(index_file(p, collection=collection))
        except Exception as e:  # noqa: BLE001 - UI에 그대로 표시
            results.append({"file": str(p), "error": str(e)})
    return results
