"""公開資訊觀測站（docs/02 C1–C2）。務必單執行緒；節流與 WAF 暫停由 Client 處理。"""
from __future__ import annotations

import datetime as dt

from bs4 import BeautifulSoup

from ..http import Client
from ..util import roc_to_date, roc_year, to_int, num

STAPAP1_URL = "https://mops.twse.com.tw/mops/api/stapap1"
T56SB12_URL = "https://mopsov.twse.com.tw/mops/web/ajax_t56sb12"

MARKET_SALE_KEYS = ("一般交易", "盤後定價", "鉅額", "逐筆", "拍賣")
CANCEL_KEYS = ("撤", "取消", "更正")


# ---------- C1 stapap1 董監事持股餘額（歷史月份） ----------
def fetch_stapap1(c: Client, code: str, roc_y: int, month: int) -> dict:
    body = {"companyId": code, "dataType": "2", "year": str(roc_y), "month": str(month)}  # month 不補零
    return c.json("POST", STAPAP1_URL, key=f"stapap1/{roc_y}{month:02d}/{code}.json", json=body)


def parse_stapap1(j: dict) -> list[dict]:
    """回傳逐人列：title, name, elected, held, pledged, pledge_pct, family, family_pledged。

    實測欄位（2026-12-21，titles 欄）：[職稱, 姓名, 選任時持股, 目前持股, 設質股數, 設質股數佔持股比例,
    內部人關係人目前持股合計, 關係人設質股數, 關係人設質比例]；比例欄含 % 符號。
    """
    pc = ((j or {}).get("result") or {}).get("parentCompany") or {}
    rows = []
    for r in pc.get("data") or []:
        rows.append({
            "title": (r[0] or "").strip(), "name": (r[1] or "").strip(),
            "elected": to_int(r[2]), "held": to_int(r[3]), "pledged": to_int(r[4]),
            "pledge_pct": num(str(r[5]).replace("%", "")), "family": to_int(r[6]) if len(r) > 6 else None,
            "family_pledged": to_int(r[7]) if len(r) > 7 else None,
        })
    return rows


def parse_stapap1_total(j: dict) -> dict | None:
    """官方合計（已依法人去重）：allDirectorSupervisor 等 → {key: (持股, 設質, 比例%)}（股）。"""
    t = (((j or {}).get("result") or {}).get("parentCompany") or {}).get("total")
    if not t:
        return None
    return {k: (to_int(v[0]), to_int(v[1]), num(str(v[2]).replace("%", ""))) for k, v in t.items()}


# ---------- C2 t56sb12 上市公司持股轉讓日報表（事前申報） ----------
def fetch_t56sb12(c: Client, d: dt.date, report: str = "SY") -> str:
    form = {"run": "", "step": "2", "year": str(roc_year(d)), "month": f"{d.month:02d}",
            "day": f"{d.day:02d}", "report": report, "firstin": "true"}
    return c.text("POST", T56SB12_URL, key=f"{d}/t56sb12_{report}.html", data=form)


def is_market_sale(method: str) -> bool:
    return any(k in (method or "") for k in MARKET_SALE_KEYS)


def parse_t56sb12(html: str) -> list[dict]:
    """解析 18 欄（上市 SY）或 17 欄（上櫃 OY）資料列；前 17 欄相同。排除撤銷／取消／更正。轉讓股數＝預定轉讓總股數(自有＋信託)。"""
    soup = BeautifulSoup(html or "", "lxml")
    out = []
    for tr in soup.find_all("tr"):
        cells = [" ".join(td.get_text(" ", strip=True).split()) for td in tr.find_all(["td", "th"], recursive=False)]
        if len(cells) not in (17, 18) or tr.find("th", recursive=False):   # 上市 18 欄、上櫃 17 欄（無「是否申報持股未完成轉讓」）
            continue
        status = cells[0]
        if any(k in status for k in CANCEL_KEYS):
            continue
        d = roc_to_date(cells[1])
        if d is None:
            continue
        own, trust = to_int(cells[12]) or 0, to_int(cells[13]) or 0
        out.append({
            "date": d.isoformat(), "code": cells[2].strip(), "name": cells[3].strip(),
            "role": cells[4], "person": cells[5], "method": cells[6],
            "market_sale": is_market_sale(cells[6]),
            "shares_own": own, "shares_trust": trust, "shares_total": own + trust,
            "period": cells[16], "change_status": status,
        })
    return out
