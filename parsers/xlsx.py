"""XLSX/XLS 텍스트 추출 (pandas) — 시트별 행 직렬화."""

from pathlib import Path


def extract(path: Path) -> list[dict]:
    try:
        import pandas as pd
    except ImportError as e:
        raise RuntimeError("pandas가 필요합니다: pip install pandas openpyxl") from e

    out = []
    xls = pd.ExcelFile(str(path))
    for sheet in xls.sheet_names:
        df = xls.parse(sheet, header=None, dtype=str).fillna("")
        rows = [
            " | ".join(str(v) for v in row if str(v).strip())
            for row in df.values.tolist()
        ]
        text = "\n".join(r for r in rows if r).strip()
        if text:
            out.append({"text": text, "location": f"sheet:{sheet}"})
    return out
