# DART 재무제표 조회

DART(금융감독원 전자공시시스템) OpenAPI를 통해 특정 회사의 재무상태표, 손익계산서, 현금흐름표를 조회합니다.

## 설치

```bash
pip install -r requirements.txt
```

## API 키 설정

1. [DART OpenAPI](https://opendart.fss.or.kr/) 회원가입 후 API 키 발급
2. `.env.example`을 복사해 `.env` 파일 생성

```bash
cp .env.example .env
# .env 파일에 발급받은 API 키 입력
```

## 사용법

```bash
python main.py <회사명> <사업연도> [옵션]
```

### 예시

```bash
# 삼성전자 2023년 별도 사업보고서
python main.py 삼성전자 2023

# 삼성전자 2023년 연결 사업보고서
python main.py 삼성전자 2023 --fs 연결

# 카카오 2022년 반기보고서
python main.py 카카오 2022 --report 반기보고서

# API 키를 직접 전달
python main.py 삼성전자 2023 --api-key YOUR_API_KEY
```

### 옵션

| 옵션 | 설명 | 기본값 |
|------|------|--------|
| `--report` | 보고서 종류 (사업보고서/반기보고서/1분기보고서/3분기보고서) | 사업보고서 |
| `--fs` | 재무제표 구분 (별도/연결) | 별도 |
| `--api-key` | DART API 키 | 환경변수 DART_API_KEY |

## 출력 항목

- **재무상태표 (BS)**: 자산, 부채, 자본 현황
- **손익계산서 (IS)** 또는 **포괄손익계산서 (CIS)**: 매출, 영업이익, 순이익
- **현금흐름표 (CF)**: 영업/투자/재무활동 현금흐름

금액 단위: 억원

---

# 감사보조 AI (Phase 1: 기준 학습·검색)

감사기준·회계기준·기타기준 문서를 로컬에 인덱싱하고, 근거를 인용하는 질의응답을
제공하는 Streamlit 앱입니다. 회사 자료(기밀)는 다음 단계(Phase 2)에서 익명화 후
진단합니다.

## 보안 설계
- **임베딩·검색은 100% 로컬**(sentence-transformers + Chroma). 인덱싱 단계에서
  외부로 나가는 데이터가 없습니다.
- **AI 추론(질의응답)만 Claude API**(`claude-opus-4-8`)를 사용합니다. 현재 인덱싱
  대상은 **공개 기준 문서**이므로 기밀성 문제가 없습니다.

## 설치 및 실행

```bash
pip install -r requirements.txt

# .env 에 ANTHROPIC_API_KEY 설정 (DART_API_KEY 와 별개)
cp .env.example .env

streamlit run app.py
```

> 최초 실행 시 한국어 임베딩 모델(BGE-m3)을 자동으로 내려받습니다(수백 MB).

## 사용법
1. **① 기준 문서 인덱싱** 탭에서 기준 문서(PDF/HWP/DOCX/XLSX/TXT)를 업로드 → 인덱싱
2. **② 질의응답** 탭에서 질문 입력 → 기준 근거(인용)와 함께 답변 확인

## 구성
| 파일 | 역할 |
|------|------|
| `app.py` | Streamlit UI |
| `parsers/` | 형식별 텍스트 추출(PDF·HWP·DOCX·XLSX·TXT) |
| `chunking.py` | 문단/길이 기반 청킹 |
| `embedder.py` | 로컬 임베딩(BGE-m3) |
| `vectorstore.py` | Chroma 로컬 벡터 저장소 |
| `ingest.py` | 파싱→청킹→임베딩→저장 파이프라인 |
| `rag.py` / `claude_client.py` | 검색 + Claude 근거 인용 답변 |

## 참고
- HWP는 한글 5.0(OLE) 형식만 지원합니다. 신형 **HWPX**는 한글에서 PDF/DOCX로
  저장 후 업로드하세요.
- Phase 2(회사자료 진단)는 `dart_api.py`의 재무제표 파싱을 재사용할 예정입니다.
