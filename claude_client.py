"""Claude(claude-opus-4-8) 호출 — 기준 발췌 기반 근거 인용 질의응답.

검색된 기준 발췌를 document 블록(citations 활성화)으로 전달해 모델이 근거를
인용하도록 한다. 시스템 프롬프트에는 prompt caching을 적용해 반복 질의 비용을
낮춘다.
"""

import os

MODEL = "claude-opus-4-8"

_SYSTEM = (
    "당신은 한국 회계감사 실무를 돕는 유능한 감사보조인입니다. "
    "제공된 '기준 발췌' 문서에 근거해서만 답하고, 발췌로 확인되지 않는 내용은 "
    "추측임을 명확히 구분하세요. 각 핵심 주장에는 근거가 된 문서를 인용하세요. "
    "발췌에 근거가 없으면 '제공된 기준에서 확인되지 않음'이라고 답하세요. "
    "답변은 한국어로, 감사 실무자가 바로 활용할 수 있도록 간결하고 정확하게 작성합니다."
)


def _client():
    try:
        import anthropic
    except ImportError as e:
        raise RuntimeError("anthropic이 필요합니다: pip install anthropic") from e
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY 환경변수가 필요합니다 (.env 파일).")
    return anthropic.Anthropic()


def answer_with_citations(question: str, chunks: list[dict]) -> tuple[str, list[dict]]:
    """질문 + 검색 발췌 → (답변 텍스트, 인용 목록)."""
    client = _client()

    content = []
    for i, c in enumerate(chunks):
        title = c.get("source", "") or f"문서{i + 1}"
        loc = c.get("location", "")
        if loc:
            title = f"{title} ({loc})"
        content.append({
            "type": "document",
            "source": {
                "type": "text",
                "media_type": "text/plain",
                "data": c["text"],
            },
            "title": title,
            "citations": {"enabled": True},
        })
    content.append({"type": "text", "text": f"질문: {question}"})

    resp = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        thinking={"type": "adaptive"},
        system=[{
            "type": "text",
            "text": _SYSTEM,
            "cache_control": {"type": "ephemeral"},
        }],
        messages=[{"role": "user", "content": content}],
    )

    answer_parts, citations = [], []
    for block in resp.content:
        if block.type == "text":
            answer_parts.append(block.text)
            for cit in (getattr(block, "citations", None) or []):
                citations.append({
                    "title": getattr(cit, "document_title", "") or "",
                    "cited_text": getattr(cit, "cited_text", "") or "",
                })
    return "".join(answer_parts), citations
