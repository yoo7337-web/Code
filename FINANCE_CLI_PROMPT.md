# 프롬프트: 부부 자산계획 CLI 구현 요청

아래 내용을 **다른 노트북의 Claude Code CLI에 그대로 붙여넣어** 작업을 시작하면 됩니다.
(이 저장소는 기존에 DART 재무제표 조회 CLI — Python·argparse·pandas·tabulate — 가 들어있고,
같은 스택/코드 스타일을 재사용하되 **독립된** 개인 재무 CLI를 새로 추가하는 작업입니다.)

---

## 작업 요청 (이 줄부터 CLI에 붙여넣기)

신혼 부부(소유자: **류동수 / 김진선 / 공동**)가 공동 자산을 30억/5년 목표로 불리기 위한
**개인 재무 관리 CLI**를 새로 구현해줘. 노트북에서 직접 실행하며, 민감 금액은 커밋하지 않고
빈 템플릿/원장만 두고 내가 직접 채울 거야. 기존 repo의 DART CLI(`main.py`)와 같은 스택
(Python·argparse·pandas·tabulate)·코드 스타일(한국어 출력, `format_amount` 억원 포맷,
`"="*60` 섹션 헤더, 에러 시 한국어 메시지 + `sys.exit(1)`)을 재사용하되, DART API와는
독립된 별도 명령으로 만들어줘.

### 기술 스택 / 의존성
- 기존: pandas, tabulate
- 추가: `matplotlib`(HTML 대시보드 차트용), `openpyxl`(엑셀 read_excel/템플릿 쓰기용)
- `requirements.txt`에 두 의존성 추가. 차트는 PNG로 렌더 후 base64로 HTML에 인라인 임베드
  → 단일 파일·오프라인에서 안 깨짐(외부 JS/CDN 0개). 터미널 출력은 추가 의존성 없이 텍스트로.

### 파일 구조 (repo 루트, flat)
| 파일 | 역할 | 추적 |
|------|------|------|
| `finance_engine.py` | 순수 계산/데이터 모델 (순자산·예산·투영·역산·원장 집계·대시보드 지표·수익률·배분·대출) | 커밋 |
| `finance.py` | argparse 서브커맨드 CLI, tabulate + 터미널 대시보드 렌더링 | 커밋 |
| `finance_html.py` | matplotlib 차트 → base64 PNG 임베드한 단일 HTML 대시보드 생성 | 커밋 |
| `finance_import.py` | 엑셀(.xlsx) → 원장 가져오기: 컬럼 매핑·정규화·중복 제거·템플릿 생성 | 커밋 |
| `data/assets.example.json` | 자산/부채 빈 템플릿 | 커밋 |
| `data/budget.example.json` | 계획 수입/고정비/변동비 템플릿 | 커밋 |
| `data/plan.example.json` | 목표 설정(30억/60개월/연3%/시나리오) | 커밋 |
| `data/transactions.example.csv` | 거래 원장 헤더만 있는 예시 | 커밋 |
| `data/import_mapping.example.json` | 은행/카드 엑셀 컬럼 매핑 예시 | 커밋 |
| `data/networth_history.example.csv` | 순자산 스냅샷 이력 헤더(`date,net_worth,note`) | 커밋 |
| `data/allocation.example.json` | 카테고리별 목표 자산배분(합=1.0) | 커밋 |
| 사용자 실제 데이터(`data/*.json`, `transactions.csv`, `networth_history.csv`, `*.xlsx`, `dashboard.html`) | — | **gitignore** |

`.gitignore`에 추가:
```
data/*.json
data/transactions.csv
data/networth_history.csv
data/dashboard.html
data/*.xlsx
!data/*.example.json
```
README.md에 "자산계획 CLI" 섹션 추가.

### 데이터 스키마
소유자 enum은 엔진 상수 `OWNERS = ["류동수","김진선","공동"]`로 정의해 검증/반복에 사용.
금액은 **원 단위 정수**, 억원 변환은 출력 시점만.

- **assets.example.json**: `{currency, as_of, assets[], liabilities[]}`
  - 자산 항목 `{name, category, owner, amount}`
  - 부채 항목 `{name, owner, amount(잔액,양수), annual_rate?, remaining_months?, repayment_type?("원리금균등"|"원금균등")}`
    — 뒤 3개는 대출 시뮬레이션용 선택 필드(없으면 시뮬 스킵, 순자산엔 amount만 차감)
- **budget.example.json**: `{currency, income[], fixed_costs[], variable_expenses[]}`,
  항목 `{name, owner, monthly_amount}`(지출은 category 포함)
- **plan.example.json**: `{target_net_worth:3000000000, horizon_months:60,
  assumed_annual_return:0.03, scenario_returns:[0.0,0.03,0.05,0.07,0.10], recent_months_window:3}`
- **transactions.example.csv**: 헤더 `date,owner,type,category,amount,memo`
  (`type`=`수입|지출`, `owner`∈OWNERS, `date`=`YYYY-MM-DD`, `amount`=원 단위 양수)
- **allocation.example.json**: `{target:{"<category>":0.0~1.0,...}}` 합계 1.0
- **networth_history.example.csv**: 헤더 `date,net_worth,note`

### 엔진 함수 (`finance_engine.py`, 순수 함수)
기호: NW0=현재 순자산, i=월수익률=r/12, n=개월, T=목표. 기말 적립 연금.
- `project_fv(nw0, monthly, annual_return, months)`: i==0→`nw0+monthly*months`,
  else `nw0*(1+i)^n + monthly*(((1+i)^n-1)/i)`
- `required_monthly(nw0, target, annual_return=0.03, months)` ← **메인**: i==0→`(target-nw0)/months`,
  else `(target - nw0*(1+i)^n)/(((1+i)^n-1)/i)`. 성장만으로 달성 시 0.0. months<=0→ValueError
- `required_return(nw0, target, monthly, months)`→Optional[float]: 이분법(f(r)=project_fv-target 단조증가).
  target<=nw0→0; f(0)>=0→0; f(1.0)<0→None; else lo,hi=0,1 200회 이분
- `feasibility(...)`→`{required_return, required_monthly, fv_at_assumed, gap, verdict}`.
  verdict: None→"비현실적", req_return<=가정→"달성 가능", <=0.12→"도전적이나 가능", >0.12→"공격적(위험)"
- `scenario_table(...)`→DataFrame: scenario_returns별 `[연수익률, 5년후 순자산(억원), 목표대비(억원), 달성여부]`

**원장 집계**
- `load_transactions(path)`→DataFrame: date 파싱, type/owner 검증
- `aggregate_ledger(tx_df, period, owner=None)` (period∈"W"|"M"): pandas Grouper(freq=period)로
  기간별 그룹. 반환 `{period_df(수입/지출/순저축/누적), category_df(기간×카테고리 피벗),
  by_owner_df(OWNERS별 수입·지출·순)}`. owner 지정 시 해당 소유자만 필터(인원별 화면용)
- `actual_monthly_savings(tx_df)`→Series: 월별(수입−지출), 최근 N개월 평균은 recent_months_window
- `plan_vs_actual(budget_data, tx_df, period)`→DataFrame: 카테고리별 계획 vs 실적(차이/달성률)
- `savings_gap(required_monthly, actual_monthly_series)`→DataFrame ← **핵심**:
  월별 `[월, 실제 저축, 필요 저축, 차이(실제−필요), 누적 차이]`. 주 단위 마감 시 필요액은 `*12/52` 환산

**대시보드 지표**
- `dashboard_metrics(assets, budget, plan, tx_df)`→dict: 위 함수들을 조합해 한 번에 산출.
  목표 진행률(net_worth, target, progress=nw/target 0~1클램프, remaining, months_left),
  필요 저축(required_monthly@3%, recent_actual_savings, savings_diff),
  on-track 신호등(recent>=required→🟢"순항" / >=required*0.8→🟡"근접" / else🔴"부족"),
  이번 달 수지(당월 income/expense/savings + plan_vs_actual),
  자산 구성(카테고리·소유자별 합계), 시계열(최근 N개월 순저축·누적, scenario_table),
  실제 수익률(actual_return), 자산배분(allocation/rebalance)

**순자산 이력·실제 수익률** (가정 3%가 아닌 실제 증식 속도 추적 — ★핵심)
- `current_net_worth(assets)`→int (networth 계산 재사용)
- `upsert_snapshot(history_path, date, net_worth, note)`: append, 같은 date면 갱신
- `actual_return(history_df, tx_df)`→dict: 연속 스냅샷 구간마다 기여금(=구간 순저축, 원장에서)
  제외한 TWR 근사 `r_t=(V_end−V_begin−기여금)/V_begin`, 체인링크 후 연환산.
  스냅샷 1개뿐이면 None. 반환 `{twr_annualized, by_period_df}`
- `glidepath(nw0, target, annual_return, months)`→DataFrame: 목표 달성 필요 월별 순자산 궤적.
  실제 스냅샷 겹쳐 선행/지연 판단

**자산 배분·리밸런싱** (★핵심)
- `allocation(assets)`→DataFrame: 카테고리별 합계·현재 비중
- `rebalance(assets, target)`→DataFrame: `[현재비중, 목표비중, 편차%p, 조정금액(+매수/−매도)]`.
  target에 없는 카테고리 목표 0, 합계≠1.0이면 경고+정규화

**대출 상환 시뮬레이션**
- `amortization_schedule(principal, annual_rate, months, repayment_type)`→DataFrame:
  월별 `[회차, 납입액, 이자, 원금, 잔액]`. 원리금균등=PMT 공식, 원금균등=원금정액+잔액이자. rate==0 선형
- `loan_summary(schedule)`→dict: `{월납입, 총이자, 총상환}`
- `payoff_vs_invest(loan, extra_monthly, invest_return)`→dict: 매월 extra 조기상환 시 이자 절감액 vs
  같은 돈 투자 시 기대 수익 비교(대출금리>투자수익률이면 상환 우위)

### CLI 서브커맨드 (`finance.py`)
argparse subparsers + RawTextHelpFormatter. 전역 `--assets/--budget/--plan/--ledger PATH`(기본 data/...).
- `init` — 누락된 `data/*.example.*`→실제 파일 복사(기존 보존), transactions.csv 헤더 생성, 안내 출력
- `networth` — 자산/부채 표 + 소유자별 소계 + `순자산: X 억원`
- `budget` — 수입/고정비/변동비 표 + 총수입·총지출·월 잉여·저축률
- `add` — 거래 1건 직접 추가. `--date(기본 오늘) --owner --type 수입|지출 --category --amount --memo`.
  CSV append(중복 제거 적용), 확인 출력
- `import FILE.xlsx` — 엑셀 수시 업로드. `--mapping NAME|PATH`(기본 "기본"), `--sheet`, `--dry-run`.
  load_excel→dedupe_and_append 후 `추가 N건 / 중복 스킵 M건 / 무효 K건` 출력.
  `import --make-template [PATH]`로 빈 템플릿 .xlsx 생성
- `report` — `--period week|month`(기본 month), `--owner`(생략=종합). 기간별/카테고리별/소유자별 표 +
  계획 대비 실적 + 필요 저축액 대비 실제 저축액 차이. --owner 지정 시 개별 화면
- `plan` — `--target`(기본 30억), `--years`|`--months`(기본 60), `--return`(기본 0.03) 재정의.
  현재 순자산, 연3% 가정 필요 월저축, 최근 평균 실제 저축액과 차이, 필요 연수익률, 시나리오 표, verdict
- `snapshot` — 현재 순자산을 networth_history.csv에 기록. `--date --note`
- `allocation` — 카테고리별 현재 vs 목표 비중, 편차·리밸런싱(매수/매도 금액) 표
- `loan` — 부채 중 상환필드 있는 항목 스케줄 요약. `--extra 금액 --invest-return r`로 조기상환 vs 투자 비교
- `dashboard` (또는 **인자 없음 = 기본 첫 화면**) — dashboard_metrics 한 화면 요약. `--owner`로 인원별.
  `--html [PATH]`(기본 data/dashboard.html, 인원별은 dashboard_<owner>.html), `--open`이면 webbrowser.open
- `all` — networth→budget→report→plan 상세 순차 출력(드릴다운)

### 대시보드 위젯 (터미널 텍스트 + HTML matplotlib 둘 다)
1. **목표 진행률 + on-track 신호등**: 진행 바 `[██████░░░░] 32% · 9.6억/30억` + 신호등 +
   `실제 320만 vs 필요 410만 (−90만/월)`. HTML은 게이지 + 색 배지
2. **핵심 숫자 4칸 + 이번 달 수지**: 현재 순자산/남은 금액/남은 개월/필요 월저축 + 당월 수지 + 계획대비실적
3. **자산 구성 비중(+목표 배분)**: 카테고리·소유자별 가로 막대 + 목표 배분 편차. HTML은 도넛 + 현재vs목표 막대
4. **저축·순자산 추이 + 성장 투영**: 최근 N개월 순저축 스파크라인(`▁▂▃▄▅▆▇█`) + 누적 +
   실제 연환산 수익률 vs 필요 수익률. HTML은 순자산 실제 궤적(스냅샷) vs 글라이드패스/목표선 +
   시나리오별(0/3/5/7%) 5년 투영 곡선

HTML 생성(`finance_html.py`): matplotlib Agg 백엔드 → BytesIO PNG → base64 → `<img src="data:image/png;base64,...">`.
한글 폰트 자동 탐색(NanumGothic/AppleGothic/Malgun Gothic), 없으면 경고 후 영문 라벨 폴백.
카드 그리드 CSS가 든 단일 .html 문자열로 조립.

### 엑셀 매핑 (`finance_import.py`)
표준 필드: `date, owner, type(수입|지출), category, amount(양수), memo`.
import_mapping.example.json 프로파일(키=프로파일명):
```json
{
  "기본": { "sheet":0, "header_row":0, "date_format":null,
    "columns":{"date":"날짜","owner":"소유자","type":"구분","category":"카테고리","amount":"금액","memo":"메모"} },
  "은행예시": { "sheet":0, "header_row":0, "date_format":"%Y.%m.%d",
    "columns":{"date":"거래일","category":"적요","memo":"내용","income":"입금액","expense":"출금액"},
    "default_owner":"류동수", "type_values":{"수입":["입금"],"지출":["출금"]}, "category_default":"기타" }
}
```
- `columns.amount`(단일 컬럼) vs `income`/`expense`(분리형) 택1. 분리형은 채워진 쪽으로 type·amount 결정
- owner 컬럼 없으면 default_owner, 있으면 컬럼값(한 파일 혼합 기본 시나리오)
- 단일 type 컬럼은 type_values로 원문값("입금"/"출금"/"카드승인")→수입/지출 매핑
- `load_excel(path, mapping)`: read_excel(openpyxl)+매핑→표준 DataFrame. owner 검증(미정의값 스킵),
  date 파싱 실패 스킵, amount 비숫자/0 스킵. 처리 요약 반환
- `dedupe_and_append(tx_df_new, ledger_path)`: 키 `(date,owner,type,category,amount,memo)` 대조해
  **신규만 append**. 반환 `{added, skipped_dup, skipped_invalid}`. → 같은 파일 재업로드해도 안전
- `make_template(path)`: 표준 컬럼 헤더 + 예시 1행 .xlsx 생성

### 엣지 케이스 (반드시 처리)
i=0 선형 분기 / 음수 저축(지출>수입) 경고·표시 / NW0>=T → 진행률 100%·🟢 / 비현실적(연100%로도 부족→None) /
placeholder 행(빈 name+0원) 스킵 / 알 수 없는 owner·type→원장 ValueError·import 경고+스킵 /
빈 원장→report "거래 없음", dashboard "데이터 없음"·목표/필요저축은 정상 / 총수입 0 저축률 "-" /
matplotlib 미설치→터미널 정상, --html만 안내 후 스킵 / openpyxl 미설치→import만 안내 후 스킵 /
한글 폰트 없으면 영문 폴백 / 스파크라인 단일점·동일값(분모 0) 가드 /
엑셀 매핑 컬럼 없음→명확한 에러 / income·expense 둘 다 빈 행 스킵·둘 다 채워진 행 경고 /
금액 콤마·통화기호 파싱(실패 시 스킵) / 스냅샷 0~1개→수익률 None("이력 부족") /
TWR V_begin=0 가드 / allocation 목표 합계≠1.0 정규화+경고·파일 없으면 현재 비중만 /
부채 상환필드 없음→loan "시뮬레이션할 대출 없음" / payoff_vs_invest invest_return 미지정 시 plan 가정수익률 사용

### 검증
1. `python finance.py init` → 데이터 파일 생성, example 무변경
2. 표본(NW0=1억,T=30억,n=60,r=0.03) `plan` → required_monthly 독립 계산 대조, project_fv 라운드트립으로 target 일치 확인
3. `add` 몇 건 → `report --period month|week`로 표 확인
4. 엑셀: `import --make-template data/tx.xlsx` → 채워서 `import data/tx.xlsx` → 추가/중복/무효 카운트.
   같은 파일 재업로드 시 전부 "중복 스킵"(자동 중복 제거 검증). 은행예시 매핑·--dry-run 테스트
5. 인원별: `report --owner 류동수`, `dashboard --owner 김진선` 필터 확인
6. 경계: r=0, 음수 저축, NW0>target, 과도한 target, 빈 원장, 매핑 컬럼 누락
7. 출력: 큰 금액 억원 소수1자리·천단위, 퍼센트 "3.0%", savings_gap 부호 정확
8. `python finance.py`(인자 없음)·`dashboard --html --open` → 위젯·차트 확인. 미설치/폴백 동작
9. 신규: `snapshot` 2회↑ → 실제 수익률·궤적(1개면 "이력 부족"). `allocation` 리밸런싱(합=0).
   부채 상환필드 채우고 `loan`·`loan --extra 50만 --invest-return 0.05` 비교
10. `git status`에서 실제 데이터·xlsx·html 무시, *.example.* 만 신규 추적

### 커밋
명확한 메시지로 커밋. PR은 내가 명시 요청할 때만.

---

## 향후(선택) 확장 — 이번 구현 범위 아님, 추후 요청 시 추가

자산증식 관점에서 추가하면 좋은 항목들. 위 11개가 안정화된 뒤 별도로 요청할 예정.

| # | 기능 | 자산증식 기여 | 메모 |
|---|------|--------------|------|
| 12 | **재무 건전성 지표** (저축률·부채비율 DTI·비상금 개월수 패널) | 중 | 무리한 증식 전 안정성 점검 |
| 13 | **절세계좌 추적** (연금저축/IRP/ISA 한도·세제혜택 활용도) | 중 | 세후수익률 = 실질 증식 |
| 14 | **마일스톤 글라이드패스 신호등** (1·2·3년차 목표 대비 선행/지연) | 중 | on-track을 장기 궤적으로 확장 |
| 15 | **목표 달성 확률(몬테카를로)** (수익률 변동성 반영) | 하 | 고급·구현 복잡도 높음 |

확장 시에도 같은 원칙 유지: 엔진 순수 함수 + CLI 서브커맨드 + 터미널/HTML 대시보드 위젯, 한국어 출력,
민감 데이터 gitignore.
