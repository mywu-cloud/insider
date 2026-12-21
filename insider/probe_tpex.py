"""上櫃（櫃買中心）端點探測：一次試多個候選網址（新版 www/zh-tw、舊版 web/stock、OpenAPI），
輸出狀態、欄位名稱、筆數與樣本，供實作上櫃資料模組前確認。只讀取、不寫資料。"""
from __future__ import annotations

import json
import sys

from .http import Client, FetchError

D = "2026/12/18"       # 西元
R = "115/12/18"        # 民國
B = "https://www.tpex.org.tw"
CANDIDATES = {
    "收盤行情": [f"{B}/www/zh-tw/afterTrading/otc?date={D}&type=EW&response=json",
              f"{B}/www/zh-tw/afterTrading/dailyQuotes?date={D}&type=EW&response=json",
              f"{B}/web/stock/aftertrading/daily_close_quotes/stk_quote_result.php?l=zh-tw&d={R}&o=json",
              f"{B}/web/stock/aftertrading/otc_quotes_no1430/stk_wn1430_result.php?l=zh-tw&d={R}&se=EW&o=json"],
    "三大法人": [f"{B}/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date={D}&response=json",
              f"{B}/web/stock/3insti/daily_trade/3itrade_hedge_result.php?l=zh-tw&se=EW&t=D&d={R}&o=json"],
    "本益比殖利率": [f"{B}/www/zh-tw/afterTrading/peQryDate?date={D}&response=json",
                f"{B}/web/stock/aftertrading/peratio_analysis/pera_result.php?l=zh-tw&d={R}&o=json"],
    "除權息": [f"{B}/www/zh-tw/bulletin/exDailyQ?startDate=2026/08/01&endDate=2026/11/30&response=json",
            f"{B}/web/stock/exright/dailyquo/exDailyQ_result.php?l=zh-tw&d=115/08/01&ed=115/11/30&o=json"],
    "指數": [f"{B}/www/zh-tw/indexInfo/inx?date={D}&response=json", f"{B}/www/zh-tw/indexInfo/inx?date=2026/12&response=json",
           f"{B}/web/stock/iNdex_info/inxh/Inx_result.php?l=zh-tw&d=115/12&o=json",
           f"{B}/www/zh-tw/afterTrading/marketStat?date={D}&response=json"],
}
OPENAPI = ["tpex_mainboard_daily_close_quotes", "tpex_mainboard_peratio_analysis", "tpex_3insti_daily_trading",
           "mopsfin_t187ap11_O", "mopsfin_t187ap05_O", "mopsfin_t187ap14_O", "mopsfin_t187ap03_O",
           "t187ap11_O", "t187ap05_O", "t187ap14_O", "t187ap03_O", "tpex_exright_daily"]


def summarize(text: str) -> dict:
    try:
        j = json.loads(text)
    except ValueError:
        return {"type": "text", "len": len(text), "head": text[:200]}
    if isinstance(j, list):
        return {"type": "list", "rows": len(j), "keys": list(j[0].keys()) if j and isinstance(j[0], dict) else None,
                "sample": j[:2]}
    out = {"type": "dict", "keys": list(j.keys())[:20]}
    for k in ("tables", "aaData", "data"):
        if k in j:
            v = j[k]
            if k == "tables" and isinstance(v, list):
                out["tables"] = [{"title": t.get("title"), "fields": t.get("fields"), "rows": len(t.get("data") or []),
                                  "sample": (t.get("data") or [])[:2]} for t in v[:4]]
            else:
                out[k + "_rows"] = len(v)
                out[k + "_sample"] = v[:2]
    for k in ("stat", "date", "reportDate", "fields", "totalCount", "iTotalRecords"):
        if k in j:
            out[k] = j[k]
    return out


def main() -> int:
    c = Client(retries=2, timeout=60)
    def hit(name, url, method="GET", **kw):
        try:
            t = c.text(method, url, key="", **kw)
            print(json.dumps({"name": name, "url": url, "ok": True, **summarize(t)}, ensure_ascii=False)[:4000])
        except FetchError as e:
            print(json.dumps({"name": name, "url": url, "ok": False, "error": str(e)[:300]}, ensure_ascii=False))
    import datetime as dt, re, statistics
    from .util import num
    d, days = dt.date(2026, 10, 16), []
    while d <= dt.date(2026, 12, 18):
        if d.weekday() < 5:
            try:
                j = json.loads(c.text("GET", f"{B}/www/zh-tw/afterTrading/otc?date={d:%Y/%m/%d}&type=EW&response=json", key=""))
                t = (j.get("tables") or [{}])[0]
                if t.get("data"):
                    days.append((d, {r[0].strip(): r for r in t["data"]}))
            except (FetchError, ValueError) as e:
                print(json.dumps({"name": f"otc {d}", "ok": False, "error": str(e)[:100]}, ensure_ascii=False))
        d += dt.timedelta(days=1)
    codes = set().union(*(set(x) for _, x in days))
    feats = []
    for code in codes:
        if not re.fullmatch(r"[1-9]\d{3}", code):
            continue
        ser = [(x[code]) for _, x in days if code in x and num(x[code][2]) is not None]
        if len(ser) < len(days) // 2:
            continue
        closes = [num(r[2]) for r in ser]
        highs = [num(r[5]) or num(r[2]) for r in ser]
        vols = [(num(r[7]) or 0) / 1000 for r in ser]
        amts = [(num(r[8]) or 0) / 1e4 for r in ser]   # 萬元
        feats.append({"code": code, "name": ser[-1][1].strip(), "dd": (closes[-1] / max(highs) - 1) * 100, "vol": sum(vols) / len(vols),
                      "amt": sum(amts) / len(amts), "close": closes[-1]})
    out = {"name": "otc funnel", "days": len(days), "common": len(feats)}
    for v in (300, 500, 800, 1000):
        for dd in (-18, -20, -25):
            out[f"vol>={v}&dd<={dd}"] = sum(1 for f in feats if f["vol"] >= v and f["dd"] <= dd)
        out[f"vol>={v}"] = sum(1 for f in feats if f["vol"] >= v)
    deep = [f for f in feats if f["dd"] <= -18]
    a500 = {f["code"] for f in deep if f["vol"] >= 500}
    for m in (2000, 3000, 5000):
        dset = {f["code"] for f in deep if f["amt"] >= m}
        out[f"amt>={m}萬&dd<=-18"] = len(dset)
        out[f"amt{m}_and_vol500"] = len(dset & a500)
        out[f"amt{m}_only"] = len(dset - a500)
        out[f"vol500_only_vs_amt{m}"] = len(a500 - dset)
        by = {f["code"]: f for f in deep}
        if m == 3000:
            out["vol500_only_ex"] = sorted([(by[c]["name"], round(by[c]["close"], 1), round(by[c]["vol"]), round(by[c]["amt"])) for c in a500 - dset], key=lambda x: x[3])[:8]
            out["amt3000_only_ex"] = sorted([(by[c]["name"], round(by[c]["close"], 1), round(by[c]["vol"]), round(by[c]["amt"])) for c in dset - a500], key=lambda x: x[2])[:8]
    for floor in (100, 150, 200, 300):
        keep = [f for f in deep if f["amt"] >= 3000 and f["vol"] >= floor]
        drop = sorted([(f["name"], round(f["close"], 1), round(f["vol"]), round(f["amt"])) for f in deep
                       if f["amt"] >= 3000 and f["vol"] < floor], key=lambda x: x[2])
        out[f"amt3000_and_vol>={floor}"] = len(keep)
        out[f"drop_vol<{floor}"] = drop[:12]
    out["deep_amt3000_vol_quantiles"] = [round(x) for x in statistics.quantiles([f["vol"] for f in deep if f["amt"] >= 3000], n=10)]
    amts = sorted(f["amt"] for f in feats)
    out["amt_median_萬"] = round(statistics.median(amts))
    out["amt_p75_萬"] = round(amts[int(len(amts) * .75)])
    lowpx = [f for f in deep if f["vol"] >= 500 and f["close"] < 20]
    out["vol500_close<20"] = len(lowpx)
    vols = sorted(f["vol"] for f in feats)
    out["vol_median"] = round(statistics.median(vols))
    out["vol_p75"] = round(vols[int(len(vols) * .75)])
    out["dd_median"] = round(statistics.median(f["dd"] for f in feats), 1)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
