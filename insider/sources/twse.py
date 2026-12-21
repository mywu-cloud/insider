"""臺灣證券交易所 www.twse.com.tw（docs/02 A1–A4）。"""
from __future__ import annotations

import datetime as dt

from ..http import Client
from ..util import STOCK_CODE_RE, num, sign_from_html, to_int, ymd

BASE = "https://www.twse.com.tw/rwd/zh"
TAIEX_NAME = "發行量加權股價指數"


# ---------- A1 MI_INDEX 每日收盤行情 ----------
def fetch_mi_index(c: Client, d: dt.date) -> dict:
    url = f"{BASE}/afterTrading/MI_INDEX?date={ymd(d)}&type=ALLBUT0999&response=json"
    return c.json("GET", url, key=f"{d}/MI_INDEX.json")


def parse_mi_index(j: dict) -> dict | None:
    """回傳 {'prices': {code: {...}}, 'taiex': {'close','chg','chg_pct'} or None}；非交易日回傳 None。"""
    if not j or j.get("stat") != "OK" or not j.get("tables"):
        return None
    px_tables = [t for t in j["tables"] if "收盤價" in (t.get("fields") or [])]
    if not px_tables:
        return None
    t = max(px_tables, key=lambda t: len(t.get("data") or []))
    f = t["fields"]
    i = {k: f.index(k) for k in ("證券代號", "證券名稱", "成交股數", "開盤價", "最高價", "最低價", "收盤價", "漲跌(+/-)", "漲跌價差")}
    i_amt = f.index("成交金額") if "成交金額" in f else None
    i_pe = f.index("本益比") if "本益比" in f else None
    prices = {}
    for r in t.get("data") or []:
        code = r[i["證券代號"]].strip()
        if not STOCK_CODE_RE.match(code):
            continue
        close = num(r[i["收盤價"]])
        diff = num(r[i["漲跌價差"]])
        sgn = sign_from_html(r[i["漲跌(+/-)"]])
        chg = None if diff is None else sgn * diff
        prev = None if (close is None or chg is None) else close - chg
        prices[code] = {
            "code": code,
            "name": r[i["證券名稱"]].strip(),
            "open": num(r[i["開盤價"]]),
            "high": num(r[i["最高價"]]),
            "low": num(r[i["最低價"]]),
            "close": close,
            "chg": None if chg is None else round(chg, 4),
            "chg_pct": round(chg / prev * 100, 2) if prev else None,
            "vol_lots": None if num(r[i["成交股數"]]) is None else round(num(r[i["成交股數"]]) / 1000),
            "pe": num(r[i_pe]) if i_pe is not None else None,
            "amt_wan": (None if i_amt is None or num(r[i_amt]) is None else round(num(r[i_amt]) / 1e4, 1)),
        }
    taiex = None
    for tt in j["tables"]:
        fields = tt.get("fields") or []
        if not fields or fields[0] != "指數":
            continue
        for r in tt.get("data") or []:
            if r[0] == TAIEX_NAME:
                taiex = {"close": num(r[1]), "chg": None if num(r[3]) is None else sign_from_html(r[2]) * num(r[3]),
                         "chg_pct": num(r[4])}
                break
        if taiex:
            break
    return {"prices": prices, "taiex": taiex, "n_rows": len(t.get("data") or [])}


# ---------- A2 T86 三大法人買賣超 ----------
def fetch_t86(c: Client, d: dt.date) -> dict:
    url = f"{BASE}/fund/T86?date={ymd(d)}&selectType=ALLBUT0999&response=json"
    return c.json("GET", url, key=f"{d}/T86.json")


def parse_t86(j: dict) -> dict | None:
    """回傳 {code: {'foreign_lots','trust_lots'}}（張，四捨五入）；無資料回傳 None。"""
    if not j or j.get("stat") != "OK" or not j.get("data"):
        return None
    f = j["fields"]
    i_code = f.index("證券代號")
    i_for = next(k for k, x in enumerate(f) if "外陸資買賣超股數(不含外資自營商)" in x)
    i_tru = next(k for k, x in enumerate(f) if x.startswith("投信買賣超"))
    out = {}
    for r in j["data"]:
        code = r[i_code].strip()
        fs, ts = to_int(r[i_for]), to_int(r[i_tru])
        out[code] = {
            "foreign_lots": None if fs is None else round(fs / 1000),
            "trust_lots": None if ts is None else round(ts / 1000),
        }
    return out


# ---------- A3 BWIBBU_d 本益比／殖利率／淨值比 ----------
def fetch_bwibbu(c: Client, d: dt.date) -> dict:
    url = f"{BASE}/afterTrading/BWIBBU_d?date={ymd(d)}&selectType=ALL&response=json"
    return c.json("GET", url, key=f"{d}/BWIBBU_d.json")


def parse_bwibbu(j: dict) -> dict | None:
    if not j or j.get("stat") != "OK" or not j.get("data"):
        return None
    out = {}
    for r in j["data"]:
        code = r[0].strip()
        out[code] = {"name": r[1].strip(), "close": num(r[2]), "yield_pct": num(r[3]),
                     "pe": num(r[5]), "pb": num(r[6])}
    return out


# ---------- A4 TWT49U 除權除息計算結果表（待實測） ----------
def fetch_twt49u(c: Client, start: dt.date, end: dt.date) -> dict:
    url = f"{BASE}/exRight/TWT49U?startDate={ymd(start)}&endDate={ymd(end)}&response=json"
    return c.json("GET", url, key=f"TWT49U_{start}_{end}.json")


def parse_twt49u(j: dict) -> list[dict]:
    """欄位名稱尚未實測，依欄名動態對應；找不到欄位時回傳空清單而非猜測。"""
    if not j or j.get("stat") != "OK" or not j.get("data"):
        return []
    f = j.get("fields") or []

    def idx(*names):
        for n in names:
            for k, x in enumerate(f):
                if n in x:
                    return k
        return None

    i_date, i_code, i_name, i_kind = idx("資料日期"), idx("股票代號", "證券代號"), idx("名稱"), idx("權/息")
    if i_code is None:
        return []
    out = []
    for r in j["data"]:
        out.append({"date": r[i_date] if i_date is not None else None, "code": r[i_code].strip(),
                    "name": r[i_name].strip() if i_name is not None else "",
                    "kind": r[i_kind].strip() if i_kind is not None else ""})
    return out


def parse_twt49u_xr(j: dict) -> list[dict]:
    """除權（權／權息）事件。實測欄位（2026-12-21）：資料日期(民國「115年10月07日」)、股票代號、股票名稱、
    除權息前收盤價、除權息參考價、權值+息值、權/息…。
    「權」可能是配股或現金增資除權，ratio＝前收盤／參考價−1（配股時即配股率）；「權息」無法拆分，ratio＝None。"""
    import re as _re
    if not j or j.get("stat") != "OK":
        return []
    f = j.get("fields") or []
    try:
        i_d, i_c, i_p0, i_ref, i_k = (f.index(x) for x in ("資料日期", "股票代號", "除權息前收盤價", "除權息參考價", "權/息"))
    except ValueError:
        return []
    out = []
    for r in j.get("data") or []:
        kind = r[i_k].strip()
        if "權" not in kind:
            continue
        m = _re.match(r"(\d+)年(\d+)月(\d+)日", r[i_d])
        if not m:
            continue
        d = dt.date(int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3)))
        p0, ref = num(r[i_p0]), num(r[i_ref])
        ratio = round(p0 / ref - 1, 6) if kind == "權" and p0 and ref else None
        out.append({"date": d.isoformat(), "code": r[i_c].strip(), "name": r[2].strip(), "kind": kind, "ratio": ratio})
    return out
