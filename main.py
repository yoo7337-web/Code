"""DART 재무제표 조회 CLI"""

import argparse
import os
import sys

import pandas as pd
from dotenv import load_dotenv
from tabulate import tabulate

from dart_api import (
    DartAPIError,
    DartClient,
    REPORT_CODES,
    FS_TYPES,
    SJ_DIV_NAMES,
)

load_dotenv()

TARGET_SJ_DIVS = ["BS", "IS", "CIS", "CF"]


def format_amount(val) -> str:
    """금액을 억원 단위로 포맷"""
    try:
        n = float(val)
        if pd.isna(n):
            return "-"
        return f"{n / 1e8:,.1f}"
    except (TypeError, ValueError):
        return str(val) if val else "-"


def print_statement(title: str, df: pd.DataFrame) -> None:
    display_cols = {
        "account_nm": "계정명",
        "thstrm_amount": "당기(억원)",
        "frmtrm_amount": "전기(억원)",
        "bfefrmtrm_amount": "전전기(억원)",
    }

    available = {k: v for k, v in display_cols.items() if k in df.columns}
    subset = df[list(available.keys())].copy()
    subset = subset.rename(columns=available)

    for col in ["당기(억원)", "전기(억원)", "전전기(억원)"]:
        if col in subset.columns:
            subset[col] = subset[col].apply(format_amount)

    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print("=" * 60)
    print(tabulate(subset, headers="keys", tablefmt="simple", index=False))


def select_corp(client: DartClient, company_name: str) -> str:
    """회사 검색 후 corp_code 반환 (복수 결과 시 선택)"""
    print(f"\n'{company_name}' 검색 중...")
    candidates = client.find_corp_code(company_name)

    if not candidates:
        print(f"오류: '{company_name}'에 해당하는 기업을 찾을 수 없습니다.")
        sys.exit(1)

    if len(candidates) == 1:
        corp = candidates[0]
        print(f"기업 확인: {corp['corp_name']} (코드: {corp['corp_code']}, 종목코드: {corp['stock_code'] or '비상장'})")
        return corp["corp_code"]

    print(f"\n{len(candidates)}개의 기업이 검색되었습니다:")
    for i, c in enumerate(candidates[:20], 1):
        listed = f"종목코드: {c['stock_code']}" if c["stock_code"].strip() else "비상장"
        print(f"  [{i:2d}] {c['corp_name']:<30} {listed}")

    while True:
        try:
            choice = int(input("\n번호를 선택하세요: ")) - 1
            if 0 <= choice < min(len(candidates), 20):
                return candidates[choice]["corp_code"]
        except (ValueError, KeyboardInterrupt):
            pass
        print("올바른 번호를 입력해주세요.")


def main():
    parser = argparse.ArgumentParser(
        description="DART 재무제표 조회 (재무상태표 / 손익계산서 / 현금흐름표)",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("company", help="회사명 (예: 삼성전자)")
    parser.add_argument("year", help="사업연도 (예: 2023)")
    parser.add_argument(
        "--report",
        choices=list(REPORT_CODES.keys()),
        default="사업보고서",
        help="보고서 종류 (기본값: 사업보고서)",
    )
    parser.add_argument(
        "--fs",
        choices=list(FS_TYPES.keys()),
        default="별도",
        help="재무제표 구분 (기본값: 별도)",
    )
    parser.add_argument(
        "--api-key",
        default=os.getenv("DART_API_KEY"),
        help="DART API 키 (환경변수 DART_API_KEY로도 설정 가능)",
    )

    args = parser.parse_args()

    if not args.api_key:
        print("오류: DART API 키가 필요합니다.")
        print("  --api-key 옵션 또는 .env 파일의 DART_API_KEY 환경변수를 설정하세요.")
        print("  API 키 발급: https://opendart.fss.or.kr/")
        sys.exit(1)

    client = DartClient(args.api_key)

    try:
        corp_code = select_corp(client, args.company)

        reprt_code = REPORT_CODES[args.report]
        fs_div = FS_TYPES[args.fs]

        print(f"\n재무제표 조회 중: {args.company} / {args.year}년 / {args.report} / {args.fs}재무제표")

        statements = client.get_financial_statements(
            corp_code=corp_code,
            bsns_year=args.year,
            reprt_code=reprt_code,
            fs_div=fs_div,
        )

        found_any = False
        for sj_div in TARGET_SJ_DIVS:
            if sj_div in statements:
                title = SJ_DIV_NAMES.get(sj_div, sj_div)
                print_statement(title, statements[sj_div])
                found_any = True

        if not found_any:
            print("조회된 재무제표가 없습니다.")

    except DartAPIError as e:
        print(f"\nDART API 오류: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n취소되었습니다.")
        sys.exit(0)


if __name__ == "__main__":
    main()
