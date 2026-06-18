"""DOCX 텍스트 추출 (python-docx) — 문단 + 표."""

from pathlib import Path


def extract(path: Path) -> list[dict]:
    try:
        import docx
    except ImportError as e:
        raise RuntimeError("python-docx가 필요합니다: pip install python-docx") from e

    document = docx.Document(str(path))
    lines = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            line = " | ".join(c for c in cells if c)
            if line:
                lines.append(line)

    text = "\n".join(lines).strip()
    return [{"text": text, "location": ""}] if text else []
