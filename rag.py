"""RAG 오케스트레이션: 로컬 검색 + Claude 근거 인용 답변."""

from claude_client import answer_with_citations
from vectorstore import search


def ask(question: str, k: int = 5) -> dict:
    chunks = search(question, k=k)
    if not chunks:
        return {
            "answer": "인덱싱된 기준 문서가 없습니다. 먼저 '① 기준 문서 인덱싱'에서 "
                      "기준 문서를 업로드·인덱싱하세요.",
            "citations": [],
            "chunks": [],
        }
    answer, citations = answer_with_citations(question, chunks)
    return {"answer": answer, "citations": citations, "chunks": chunks}
