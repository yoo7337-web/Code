"""감사보조 AI — Streamlit 앱 (Phase 1: 기준 학습·검색).

실행: streamlit run app.py
"""

import os
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="감사보조 AI", page_icon="📚", layout="wide")
st.title("📚 감사보조 AI — 기준 지식베이스")

with st.sidebar:
    st.header("상태")
    st.write("ANTHROPIC_API_KEY:", "✅" if os.getenv("ANTHROPIC_API_KEY") else "❌ 미설정 (.env)")
    try:
        from vectorstore import stats
        st.write("인덱싱된 청크:", stats()["count"])
    except Exception as e:  # noqa: BLE001
        st.write("인덱스:", f"초기화 전 ({e})")
    st.caption(
        "감사·회계 기준은 공개자료입니다. 임베딩·검색은 로컬에서만 수행되며, "
        "AI 추론에만 Claude API를 사용합니다. (회사자료 진단은 Phase 2에서 익명화 처리)"
    )

tab1, tab2 = st.tabs(["① 기준 문서 인덱싱", "② 질의응답"])

with tab1:
    st.subheader("감사·회계·기타 기준 문서 업로드")
    from parsers import SUPPORTED
    st.caption(f"지원 형식: {', '.join(SUPPORTED)}")
    files = st.file_uploader("기준 문서 선택", accept_multiple_files=True)
    if st.button("인덱싱 실행", disabled=not files):
        from ingest import index_files
        tmpdir = Path(tempfile.mkdtemp())
        paths = []
        for f in files:
            p = tmpdir / f.name
            p.write_bytes(f.getbuffer())
            paths.append(p)
        with st.spinner("파싱·임베딩 중... (최초 실행 시 임베딩 모델 다운로드)"):
            results = index_files(paths)
        for r in results:
            if "error" in r:
                st.error(f"{Path(r['file']).name}: {r['error']}")
            else:
                st.success(
                    f"{Path(r['file']).name}: 섹션 {r['sections']}개 → 청크 {r['chunks']}개 인덱싱"
                )

with tab2:
    st.subheader("기준 근거 질의응답")
    q = st.text_input("질문", placeholder="예: 수익인식 시점 판단의 핵심 기준은?")
    k = st.slider("검색 발췌 수", 3, 10, 5)
    if st.button("질의", disabled=not q):
        from rag import ask
        with st.spinner("검색·추론 중..."):
            try:
                res = ask(q, k=k)
            except Exception as e:  # noqa: BLE001
                st.error(str(e))
                res = None
        if res:
            st.markdown("### 답변")
            st.markdown(res["answer"] or "_답변 없음_")
            if res["citations"]:
                st.markdown("### 인용 근거")
                for c in res["citations"]:
                    st.markdown(f"- **{c['title']}**: {c['cited_text']}")
            with st.expander("검색된 발췌 보기"):
                for ch in res["chunks"]:
                    loc = ch.get("location", "")
                    st.markdown(
                        f"**{ch['source']}** {f'({loc})' if loc else ''} · "
                        f"유사도 {ch.get('score', 0):.2f}"
                    )
                    st.caption(ch["text"][:500])
