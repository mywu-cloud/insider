"""TWSE OpenAPI openapi.twse.com.tw（docs/02 B）。只提供最新期，歷史月份請用 mops.stapap1。"""
from __future__ import annotations

from ..http import Client
from ..util import num, to_int

BASE = "https://openapi.twse.com.tw/v1/opendata"
ENDPOINTS = ("t187ap11_L", "t187ap05_L", "t187ap14_L", "t187ap03_L", "t187ap12_L")


def fetch(c: Client, name: str, tag: str = "latest") -> list[dict]:
    assert name in ENDPOINTS, name
    return c.json("GET", f"{BASE}/{name}", key=f"openapi/{tag}/{name}.json")


def _g(r: dict, *keys):
    """依欄名取值；實測欄名可能帶尾端空白（例：t187ap11_L 的「選任時持股 」），比對前先去空白。"""
    for k in keys:
        if k in r:
            return r[k]
    norm = {str(kk).strip(): v for kk, v in r.items()}
    for k in keys:
        if k in norm:
            return norm[k]
    return None


def parse_t187ap11(rows: list[dict]) -> dict[str, dict]:
    """董監事持股餘額明細 → {code: {'ym': '11511', 'rows': [...]}}。"""
    out: dict[str, dict] = {}
    for r in rows or []:
        code = str(_g(r, "公司代號") or "").strip()
        if not code:
            continue
        e = out.setdefault(code, {"ym": str(_g(r, "資料年月") or ""), "rows": []})
        e["rows"].append({
            "title": str(_g(r, "職稱") or "").strip(), "name": str(_g(r, "姓名") or "").strip(),
            "elected": to_int(_g(r, "選任時持股")), "held": to_int(_g(r, "目前持股")),
            "pledged": to_int(_g(r, "設質股數")), "pledge_pct": num(_g(r, "設質股數佔持股比例")),
            "family": to_int(_g(r, "內部人關係人目前持股合計")),
            "family_pledged": to_int(_g(r, "內部人關係人設質股數")),
        })
    return out


def parse_t187ap03(rows: list[dict]) -> dict[str, dict]:
    """公司基本資料 → {code: {'shares','capital','par'}}。實收資本額直接用欄位值（KY/TDR 面額不一定 10 元）。"""
    out = {}
    for r in rows or []:
        code = str(_g(r, "公司代號", "SecuritiesCompanyCode") or "").strip()
        if code:
            out[code] = {"name": str(_g(r, "公司簡稱", "CompanyAbbreviation", "公司名稱") or "").strip(),
                         "shares": to_int(_g(r, "已發行普通股數或TDR原股發行股數", "IssueShares")),
                         "capital": to_int(_g(r, "實收資本額", "Paidin.Capital.NTDollars")),
                         "par": str(_g(r, "普通股每股面額", "ParValueOfCommonStock") or "").strip()}
    return out


def parse_t187ap05(rows: list[dict]) -> dict[str, dict]:
    out = {}
    for r in rows or []:
        code = str(_g(r, "公司代號") or "").strip()
        if code:
            out[code] = {"ym": str(_g(r, "資料年月") or ""),
                         "rev": to_int(_g(r, "營業收入-當月營收")),
                         "yoy": num(_g(r, "營業收入-去年同月增減(%)")),
                         "cum_yoy": num(_g(r, "累計營業收入-前期比較增減(%)")),
                         "industry": str(_g(r, "產業別") or "").strip()}
    return out


def parse_t187ap14(rows: list[dict]) -> dict[str, dict]:
    out = {}
    for r in rows or []:
        code = str(_g(r, "公司代號", "SecuritiesCompanyCode") or "").strip()
        if code:
            out[code] = {"year": str(_g(r, "年度", "Year") or ""), "q": str(_g(r, "季別") or ""),
                         "eps": num(_g(r, "基本每股盈餘(元)", "基本每股盈餘")),
                         "rev": to_int(_g(r, "營業收入")), "op": to_int(_g(r, "營業利益"))}
    return out
