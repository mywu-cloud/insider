"""證券櫃檯買賣中心（上櫃）端點（docs/02 E，2026-12-21 以 GitHub Actions 實測）。

- 每日收盤行情：/www/zh-tw/afterTrading/otc?date=YYYY/MM/DD&type=EW&response=json
- 三大法人：/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date=YYYY/MM/DD&response=json
- 本益比／殖利率／淨值比：/web/stock/aftertrading/peratio_analysis/pera_result.php?l=zh-tw&d=民國年/MM/DD&o=json
- 櫃買指數（月查詢）：/www/zh-tw/indexInfo/inx?date=YYYY/MM/DD&response=json
- 除權除息計算結果：/www/zh-tw/bulletin/exDailyQ?startDate=…&endDate=…&response=json（有每仟股無償配股、按持股比例仟股認購）
- OpenAPI：/openapi/v1/mopsfin_t187ap11_O、05_O、14_O、03_O（只有最新期）
"""
from __future__ import annotations

import datetime as dt

from ..http import Client
from ..util import STOCK_CODE_RE, num, roc_to_date, roc_year

T = 90  # 櫃買網站尖峰時常超過 30 秒（2026-12-21 試跑多日逾時）
BASE = "https://www.tpex.org.tw"


def _slash(d: dt.date) -> str:
    return d.strftime("%Y/%m/%d")


def _table(j: dict) -> dict | None:
    if not j or str(j.get("stat", "")).lower() != "ok":
        return None
    ts = [t for t in j.get("tables") or [] if t.get("data")]
    return ts[0] if ts else None


def _f(fields: list[str], name: str) -> int:
    return next(i for i, x in enumerate(fields) if x.replace(" ", "").replace("<br>", "").startswith(name))


# ---------- 每日收盤行情 ----------
def fetch_quotes(c: Client, d: dt.date) -> dict:
    return c.json("GET", f"{BASE}/www/zh-tw/afterTrading/otc?date={_slash(d)}&type=EW&response=json",
                  key=f"{d}/tpex_quotes.json", timeout=T)


def parse_quotes(j: dict) -> dict | None:
    """回傳與 twse.parse_mi_index 相同格式：{'prices': {code: {...}}, 'n_rows'}；非交易日回傳 None。"""
    t = _table(j)
    if not t:
        return None
    f = t["fields"]
    i = {k: _f(f, k) for k in ("代號", "名稱", "收盤", "漲跌", "開盤", "最高", "最低", "成交股數", "成交金額", "發行股數")}
    prices = {}
    for r in t["data"]:
        code = r[i["代號"]].strip()
        if not STOCK_CODE_RE.match(code):
            continue
        close, chg = num(r[i["收盤"]]), num(r[i["漲跌"]])  # 漲跌欄自帶正負號；除權息日等為「除權」字樣 → 缺值
        prev = None if close is None or chg is None else close - chg
        shares = num(r[i["成交股數"]])
        prices[code] = {"code": code, "name": r[i["名稱"]].strip(), "open": num(r[i["開盤"]]), "high": num(r[i["最高"]]),
                        "low": num(r[i["最低"]]), "close": close, "chg": chg,
                        "chg_pct": round(chg / prev * 100, 2) if prev else None,
                        "vol_lots": None if shares is None else round(shares / 1000),
                        "amt_wan": None if num(r[i["成交金額"]]) is None else round(num(r[i["成交金額"]]) / 1e4, 1),
                        "issued": num(r[i["發行股數"]])}
    return {"prices": prices, "n_rows": len(t["data"])}


# ---------- 三大法人 ----------
def fetch_insti(c: Client, d: dt.date) -> dict:
    return c.json("GET", f"{BASE}/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date={_slash(d)}&response=json",
                  key=f"{d}/tpex_insti.json", timeout=T)


def parse_insti(j: dict) -> dict | None:
    """欄位（實測 24 欄）：代號、名稱、外資(不含外資自營商)買/賣/超[2-4]、外資自營商[5-7]、外資合計[8-10]、
    投信[11-13]、自營商自行[14-16]、自營商避險[17-19]、自營商合計[20-22]、三大法人合計[23]。"""
    t = _table(j)
    if not t:
        return None
    out = {}
    for r in t["data"]:
        if len(r) < 24:
            continue
        fs, ts = num(r[4]), num(r[13])
        out[r[0].strip()] = {"foreign_lots": None if fs is None else round(fs / 1000),
                             "trust_lots": None if ts is None else round(ts / 1000)}
    return out


# ---------- 本益比／殖利率／淨值比 ----------
def fetch_pe(c: Client, d: dt.date) -> dict:
    return c.json("GET", f"{BASE}/web/stock/aftertrading/peratio_analysis/pera_result.php?l=zh-tw"
                         f"&d={roc_year(d)}/{d.month:02d}/{d.day:02d}&o=json", key=f"{d}/tpex_pe.json", timeout=T)


def parse_pe(j: dict) -> dict | None:
    """與 twse.parse_bwibbu 同格式：{code: {'name','pe','yield_pct','pb'}}。"""
    t = _table(j)
    if not t:
        return None
    f = t["fields"]
    i_pe, i_y, i_pb = _f(f, "本益比"), _f(f, "殖利率"), _f(f, "股價淨值比")
    return {r[0].strip(): {"name": str(r[1]).strip(), "pe": num(r[i_pe]), "yield_pct": num(r[i_y]), "pb": num(r[i_pb])}
            for r in t["data"]}


# ---------- 櫃買指數 ----------
def fetch_index_month(c: Client, d: dt.date) -> dict:
    return c.json("GET", f"{BASE}/www/zh-tw/indexInfo/inx?date={_slash(d)}&response=json",
                  key=f"{d:%Y-%m}/tpex_index_{d}.json", timeout=T)


def parse_index_month(j: dict) -> dict[str, dict]:
    """{'YYYY-MM-DD': {'close', 'chg', 'chg_pct'}}。"""
    t = _table(j)
    out = {}
    if not t:
        return out
    for r in t["data"]:
        day = dt.date(*map(int, r[0].split("/"))).isoformat()
        close, chg = num(r[4]), num(r[5])
        out[day] = {"close": close, "chg": chg,
                    "chg_pct": round(chg / (close - chg) * 100, 2) if close is not None and chg is not None and close != chg else None}
    return out


# ---------- 除權除息 ----------
def fetch_exright(c: Client, start: dt.date, end: dt.date) -> dict:
    return c.json("GET", f"{BASE}/www/zh-tw/bulletin/exDailyQ?startDate={_slash(start)}&endDate={_slash(end)}&response=json",
                  key=f"tpex_exright_{start}_{end}.json", timeout=T)


def parse_exright_xr(j: dict) -> list[dict]:
    """有配股或現金增資的事件：{'date','code','name','kind','stock_ratio'(每股配發股數),'sub_ratio'(每股可認購股數)}。
    上櫃表直接提供「每仟股無償配股」與「按持股比例仟股認購」，比上市用價格推算精確。"""
    t = _table(j)
    if not t:
        return []
    f = t["fields"]
    i = {k: _f(f, k) for k in ("除權息日期", "代號", "名稱", "權/息", "每仟股無償配股", "按持股比例仟股認購", "現金增資股數")}
    out = []
    for r in t["data"]:
        stock = (num(r[i["每仟股無償配股"]]) or 0) / 1000
        sub = (num(r[i["按持股比例仟股認購"]]) or 0) / 1000
        if stock <= 0 and sub <= 0 and not (num(r[i["現金增資股數"]]) or 0):
            continue
        d = roc_to_date(r[i["除權息日期"]])
        out.append({"date": d.isoformat() if d else None, "code": r[i["代號"]].strip(), "name": str(r[i["名稱"]]).strip(),
                    "kind": str(r[i["權/息"]]).strip(), "ratio": round(stock, 6) if stock else None,
                    "stock_ratio": round(stock, 6), "sub_ratio": round(sub, 6)})
    return out


# ---------- OpenAPI（最新期） ----------
OPENAPI = {"t187ap11": "mopsfin_t187ap11_O", "t187ap05": "mopsfin_t187ap05_O",
           "t187ap14": "mopsfin_t187ap14_O", "t187ap03": "mopsfin_t187ap03_O"}


def fetch_openapi(c: Client, name: str, tag: str = "latest") -> list[dict]:
    # 櫃買 OpenAPI 檔案大、尖峰時回應慢（2026-12-21 試跑 30 秒逾時），放寬為 120 秒
    return c.json("GET", f"{BASE}/openapi/v1/{OPENAPI[name]}", key=f"openapi_otc/{tag}/{OPENAPI[name]}.json",
                  timeout=120)
