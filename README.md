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
