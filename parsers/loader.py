"""형식별 파서 디스패치."""

from pathlib import Path

from . import docx, hwp, pdf
from . import text as txt
from . import xlsx

_DISPATCH = {
    ".pdf": pdf.extract,
    ".hwp": hwp.extract,
    ".docx": docx.extract,
    ".xlsx": xlsx.extract,
    ".xls": xlsx.extract,
    ".txt": txt.extract,
    ".md": txt.extract,
}

SUPPORTED = sorted(_DISPATCH.keys())


def load(path) -> list[dict]:
    """파일 경로 → [{"text", "source", "location"}, ...]."""
    path = Path(path)
    fn = _DISPATCH.get(path.suffix.lower())
    if fn is None:
        raise ValueError(
            f"지원하지 않는 형식: {path.suffix} (지원: {', '.join(SUPPORTED)})"
        )
    sections = fn(path)
    for s in sections:
        s.setdefault("location", "")
        s["source"] = path.name
    return sections
