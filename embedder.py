"""로컬 임베딩 — 외부 전송 없이 sentence-transformers로 벡터화.

기본 모델 BGE-m3는 한국어를 포함한 다국어를 지원한다. 최초 호출 시 모델을
내려받아 로컬에 캐시하며, 이후 인덱싱·검색은 완전히 오프라인으로 동작한다.
"""

import os

_MODEL_NAME = os.getenv("EMBED_MODEL", "BAAI/bge-m3")
_model = None


def get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise RuntimeError(
                "sentence-transformers가 필요합니다: pip install sentence-transformers"
            ) from e
        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def embed_texts(texts) -> list[list[float]]:
    model = get_model()
    vecs = model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
    return vecs.tolist()


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
