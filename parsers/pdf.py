"""PDF 텍스트 추출 (pdfplumber)."""

from pathlib import Path


def extract(path: Path) -> list[dict]:
    """PDF에서 페이지별 텍스트 추출.

    Returns: [{"text": str, "location": "p.N"}, ...]
    """
    try:
        import pdfplumber
    except ImportError as e:
        raise RuntimeError("pdfplumber가 필요합니다: pip install pdfplumber") from e

    sections = []
    with pdfplumber.open(str(path)) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            if text.strip():
                sections.append({"text": text, "location": f"p.{i}"})
    return sections
