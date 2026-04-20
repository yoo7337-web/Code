"""DART(금융감독원 전자공시시스템) OpenAPI 클라이언트"""

import io
import zipfile
import xml.etree.ElementTree as ET
from typing import Optional

import requests
import pandas as pd

DART_BASE_URL = "https://opendart.fss.or.kr/api"

REPORT_CODES = {
    "사업보고서": "11011",
    "반기보고서": "11012",
    "1분기보고서": "11013",
    "3분기보고서": "11014",
}

FS_TYPES = {
    "별도": "OFS",
    "연결": "CFS",
}

SJ_DIV_NAMES = {
    "BS": "재무상태표",
    "IS": "손익계산서",
    "CIS": "포괄손익계산서",
    "CF": "현금흐름표",
    "SCE": "자본변동표",
}


class DartAPIError(Exception):
    pass


class DartClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.session = requests.Session()
        self._corp_code_df: Optional[pd.DataFrame] = None

    def _get(self, endpoint: str, params: dict) -> dict:
        params["crtfc_key"] = self.api_key
        resp = self.session.get(f"{DART_BASE_URL}/{endpoint}", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") not in ("000", "013"):
            raise DartAPIError(f"[{data.get('status')}] {data.get('message')}")
        return data

    def load_corp_codes(self) -> pd.DataFrame:
        """전체 기업 고유번호 목록 다운로드 및 파싱"""
        resp = self.session.get(
            f"{DART_BASE_URL}/corpCode.xml",
            params={"crtfc_key": self.api_key},
            timeout=60,
        )
        resp.raise_for_status()

        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            xml_data = zf.read("CORPCODE.xml")

        root = ET.fromstring(xml_data)
        rows = []
        for item in root.findall("list"):
            rows.append({
                "corp_code": item.findtext("corp_code", "").strip(),
                "corp_name": item.findtext("corp_name", "").strip(),
                "stock_code": item.findtext("stock_code", "").strip(),
                "modify_date": item.findtext("modify_date", "").strip(),
            })

        self._corp_code_df = pd.DataFrame(rows)
        return self._corp_code_df

    def find_corp_code(self, company_name: str) -> list[dict]:
        """회사명으로 기업 코드 검색 (부분 일치)"""
        if self._corp_code_df is None:
            self.load_corp_codes()

        df = self._corp_code_df
        matched = df[df["corp_name"].str.contains(company_name, na=False)].copy()

        # 상장사 우선 정렬
        matched["is_listed"] = matched["stock_code"].str.strip().str.len() > 0
        matched = matched.sort_values("is_listed", ascending=False)

        return matched[["corp_code", "corp_name", "stock_code"]].to_dict("records")

    def get_financial_statements(
        self,
        corp_code: str,
        bsns_year: str,
        reprt_code: str = "11011",
        fs_div: str = "OFS",
    ) -> dict[str, pd.DataFrame]:
        """
        단일회사 전체 재무제표 조회

        Returns:
            {'BS': DataFrame, 'IS': DataFrame, 'CF': DataFrame, ...}
        """
        data = self._get(
            "fnlttSinglAcntAll.json",
            {
                "corp_code": corp_code,
                "bsns_year": bsns_year,
                "reprt_code": reprt_code,
                "fs_div": fs_div,
            },
        )

        if not data.get("list"):
            raise DartAPIError("재무제표 데이터가 없습니다.")

        df = pd.DataFrame(data["list"])

        # 금액 컬럼 숫자 변환
        amount_cols = ["thstrm_amount", "frmtrm_amount", "bfefrmtrm_amount"]
        for col in amount_cols:
            if col in df.columns:
                df[col] = (
                    df[col]
                    .astype(str)
                    .str.replace(",", "")
                    .str.replace("-", "0")
                    .pipe(pd.to_numeric, errors="coerce")
                )

        result = {}
        for sj_div in df["sj_div"].unique():
            subset = df[df["sj_div"] == sj_div].copy()
            result[sj_div] = subset

        return result

    def get_company_info(self, corp_code: str) -> dict:
        """기업 기본 정보 조회"""
        data = self._get("company.json", {"corp_code": corp_code})
        return data
