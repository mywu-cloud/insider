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
    from .sources import mops
    import datetime as dt, re, collections
    from bs4 import BeautifulSoup
    for day in (dt.date(2026, 12, 15), dt.date(2026, 12, 18)):
        html = mops.fetch_t56sb12(c, day, report="OY")
        soup = BeautifulSoup(html, "lxml")
        trs = soup.find_all("tr")
        cnt = collections.Counter(len(tr.find_all(["td", "th"], recursive=False)) for tr in trs)
        rows = [[" ".join(td.get_text(" ", strip=True).split()) for td in tr.find_all(["td", "th"], recursive=False)] for tr in trs]
        data = [r for r in rows if any(re.fullmatch(r"\d{3}/\d{2}/\d{2}", x) for x in r)]
        print(json.dumps({"name": f"t56sb12 OY {day}", "len": len(html), "tr": len(trs), "cells": dict(cnt),
                          "data_rows": len(data), "samples": data[:3]}, ensure_ascii=False)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
