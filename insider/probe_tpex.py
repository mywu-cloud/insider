"""上櫃（櫃買中心）端點探測與測試樣本擷取。輸出 JSON 行：{"fx": 檔名, "data": 裁切後的真實回應}。只讀取。"""
from __future__ import annotations

import json
import sys

from .http import Client, FetchError

B = "https://www.tpex.org.tw"
CODES = {"5483", "6488", "8299", "3105", "6147", "4966", "8069", "3529", "5347", "8086"}


def get(c, url):
    return c.text("GET", url, key="")


def trim_tables(j, keep):
    for t in j.get("tables") or []:
        data = t.get("data") or []
        t["data"] = [r for r in data if keep(r)] or data[:2]
    return j


def main() -> int:
    c = Client(retries=2, timeout=60)
    out = lambda name, data: print(json.dumps({"fx": name, "data": data}, ensure_ascii=False))
    try:
        j = json.loads(get(c, f"{B}/www/zh-tw/afterTrading/otc?date=2026/12/18&type=EW&response=json"))
        out("otc_quotes_2026-12-18.json", trim_tables(j, lambda r: r[0].strip() in CODES))
        j = json.loads(get(c, f"{B}/www/zh-tw/afterTrading/otc?date=2026/12/17&type=EW&response=json"))
        out("otc_quotes_2026-12-17.json", trim_tables(j, lambda r: r[0].strip() in CODES))
        j = json.loads(get(c, f"{B}/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date=2026/12/18&response=json"))
        out("otc_insti_2026-12-18.json", trim_tables(j, lambda r: r[0].strip() in CODES))
        j = json.loads(get(c, f"{B}/web/stock/aftertrading/peratio_analysis/pera_result.php?l=zh-tw&d=115/12/18&o=json"))
        out("otc_pe_2026-12-18.json", trim_tables(j, lambda r: r[0].strip() in CODES))
        j = json.loads(get(c, f"{B}/www/zh-tw/indexInfo/inx?date=2026/12/18&response=json"))
        out("otc_index_2026-12.json", j)
        j = json.loads(get(c, f"{B}/www/zh-tw/bulletin/exDailyQ?startDate=2026/08/01&endDate=2026/11/30&response=json"))
        f = (j["tables"][0]["fields"])
        i_s, i_c = f.index("每仟股無償配股"), f.index("現金增資股數")
        out("otc_exright_2026-08_11.json", trim_tables(j, lambda r: float(str(r[i_s]).replace(",", "") or 0) > 0
                                                        or float(str(r[i_c]).replace(",", "") or 0) > 0))
        from .sources import mops
        import datetime as dt
        out("t56sb12_OY_2026-12-18.html", mops.fetch_t56sb12(c, dt.date(2026, 12, 18), report="OY"))
        for n in ("mopsfin_t187ap03_O", "mopsfin_t187ap14_O", "mopsfin_t187ap05_O", "mopsfin_t187ap11_O"):
            rows = json.loads(get(c, f"{B}/openapi/v1/{n}"))
            code_key = next(k for k in rows[0] if k in ("公司代號", "SecuritiesCompanyCode"))
            out(f"openapi_{n}.json", [r for r in rows if r[code_key] in ("5483", "6488")][:6])
    except (FetchError, ValueError, KeyError) as e:
        print(json.dumps({"error": str(e)[:300]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
