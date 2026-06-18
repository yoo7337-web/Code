"""HWP(한글 5.0, OLE) 텍스트 추출 — olefile + zlib 기반.

HWP5 본문은 BodyText/Section* 스트림에 저장되며, FileHeader의 압축 플래그가
켜져 있으면 raw deflate(zlib, wbits=-15)로 압축되어 있다. 각 섹션은 레코드
스트림이고, HWPTAG_PARA_TEXT(67) 레코드의 페이로드가 UTF-16LE 문단 텍스트다.

주의: 신형 HWPX(zip+xml)는 OLE가 아니므로 여기서 처리하지 않는다.
"""

import struct
import zlib
from pathlib import Path

HWPTAG_PARA_TEXT = 0x10 + 51  # 67

# 제어 문자 폭(UTF-16 코드 단위 수). 그 외 0~31은 1 코드 단위(char control).
_INLINE = {4, 5, 6, 7, 8, 9, 19, 20}
_EXTENDED = {1, 2, 3, 11, 12, 14, 15, 16, 17, 18, 21, 22, 23}


def _records(data: bytes):
    """레코드 스트림 순회 → (tag_id, level, payload)."""
    pos, n = 0, len(data)
    while pos + 4 <= n:
        header = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        tag_id = header & 0x3FF
        level = (header >> 10) & 0x3FF
        size = (header >> 20) & 0xFFF
        if size == 0xFFF:
            size = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        yield tag_id, level, data[pos:pos + size]
        pos += size


def _para_text(payload: bytes) -> str:
    """HWPTAG_PARA_TEXT 페이로드(UTF-16LE + 제어문자) → 일반 텍스트."""
    out = []
    i, n = 0, len(payload)
    while i + 1 < n:
        code = payload[i] | (payload[i + 1] << 8)
        if code in _INLINE or code in _EXTENDED:
            i += 16  # 8 코드 단위(16바이트) 점유
            continue
        if code < 32:
            if code == 13:  # 문단 내 줄바꿈
                out.append("\n")
            i += 2
            continue
        out.append(chr(code))
        i += 2
    return "".join(out)


def extract(path: Path) -> list[dict]:
    try:
        import olefile
    except ImportError as e:
        raise RuntimeError("olefile이 필요합니다: pip install olefile") from e

    if not olefile.isOleFile(str(path)):
        raise RuntimeError(
            "HWP5(OLE) 형식이 아닙니다. HWPX 파일은 현재 지원하지 않습니다 "
            "(한글에서 PDF/DOCX로 저장 후 업로드하세요)."
        )

    ole = olefile.OleFileIO(str(path))
    try:
        compressed = True
        header = ole.openstream("FileHeader").read()
        if len(header) >= 37:
            compressed = bool(header[36] & 0x01)

        entries = sorted(
            e for e in ole.listdir()
            if len(e) == 2 and e[0] == "BodyText" and e[1].startswith("Section")
        )
        out = []
        for idx, entry in enumerate(entries):
            raw = ole.openstream(entry).read()
            data = zlib.decompress(raw, -15) if compressed else raw
            texts = []
            for tag_id, _level, payload in _records(data):
                if tag_id == HWPTAG_PARA_TEXT:
                    t = _para_text(payload).strip()
                    if t:
                        texts.append(t)
            joined = "\n".join(texts).strip()
            if joined:
                out.append({"text": joined, "location": f"Section{idx}"})
        return out
    finally:
        ole.close()
