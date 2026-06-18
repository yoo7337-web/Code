"""텍스트 청킹 — 문단/길이 기반 분할 (외부 의존성 없음)."""


def chunk_text(text: str, *, target: int = 1000, overlap: int = 150) -> list[str]:
    """문단을 모아 target 길이 근처로 자르고, overlap 만큼 앞 청크 꼬리를 잇는다."""
    text = text.strip()
    if not text:
        return []

    paras = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, buf = [], ""
    for p in paras:
        if buf and len(buf) + len(p) + 1 > target:
            chunks.append(buf)
            buf = (buf[-overlap:] + "\n" + p) if overlap else p
        else:
            buf = (buf + "\n" + p) if buf else p
    if buf:
        chunks.append(buf)

    # 단일 문단이 지나치게 길면 강제 분할
    out = []
    for c in chunks:
        if len(c) <= target * 1.5:
            out.append(c)
        else:
            step = max(1, target - overlap)
            out.extend(c[i:i + target] for i in range(0, len(c), step))
    return out


def chunk_sections(sections: list[dict], **kw) -> list[dict]:
    """[{"text","source","location"}] → [{"text","source","location"}] (분할됨)."""
    result = []
    for s in sections:
        for piece in chunk_text(s["text"], **kw):
            result.append({
                "text": piece,
                "source": s.get("source", ""),
                "location": s.get("location", ""),
            })
    return result
