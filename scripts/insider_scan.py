"""研究用（不發布）：過去 12 期，各回落門檻下「流動性合格＋回落達標＋內部人本人持股 M0→M1 增加」的檔數。
觀測站只能單執行緒，上市、上櫃依序執行。每期輸出一行 RESULT JSON。"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from insider.http import Client
from insider.markets import screen
from insider.monthly import insider_month, insider_months, month_add, price_features, trading_days, window_start

DATA = Path("data")


def runs(last: dt.date, n: int) -> list[dt.date]:
    return [month_add(last.replace(day=1), -k).replace(day=16) for k in range(n - 1, -1, -1)]


def scan(market: str, rds: list[dt.date], pct: float = 0.30):
    c = Client()
    days = trading_days(c, window_start(rds[0]), rds[-1], market)
    scr = screen(market)
    for rd in rds:
        win = [(d, mi) for d, mi in days if window_start(rd) <= d <= rd]
        f = price_features(win, {})
        liq = {k: v for k, v in f.items() if v["vol"] >= scr["avg_vol_min_lots"]
               and (not scr.get("avg_amt_min_wan") or (v.get("amt") or 0) >= scr["avg_amt_min_wan"])}
        dds = sorted(v["dd"] for v in liq.values())
        cut = dds[max(1, round(len(dds) * pct)) - 1]
        pool = {k for k, v in liq.items() if v["dd"] <= -8 or v["dd"] <= cut}
        m0, _, m1 = insider_months(rd)
        fail0 = sum(1 for s in c.stats if not s.get("ok"))
        up = set()
        for code in sorted(pool):
            h1 = insider_month(c, code, m1, None, DATA)
            h0 = insider_month(c, code, m0, None, DATA) if h1 else None
            if h1 and h0 and h1["self"] > h0["self"]:
                up.add(code)
        cnt = lambda cond: (sum(1 for k in liq if cond(liq[k]["dd"])), sum(1 for k in up if cond(liq[k]["dd"])))
        res = {"market": market, "run": rd.isoformat(), "liquid": len(liq), "p30_cut": cut,
               "dd18": cnt(lambda d: d <= -18), "dd12": cnt(lambda d: d <= -12), "dd8": cnt(lambda d: d <= -8),
               "p30": cnt(lambda d: d <= cut), "union": cnt(lambda d: d <= -18 or d <= cut),
               "fetch_fail": sum(1 for s in c.stats if not s.get("ok")) - fail0}
        print("RESULT " + json.dumps(res, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    rds = runs(dt.date(2026, 12, 16), 12)
    for m in sys.argv[1:] or ["L", "O"]:
        scan(m, rds)
