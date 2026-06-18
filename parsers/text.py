"""일반 텍스트(.txt/.md) 추출."""

from pathlib import Path


def extract(path: Path) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore").strip()
    return [{"text": text, "location": ""}] if text else []
