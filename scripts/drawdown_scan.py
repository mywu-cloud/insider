"""研究用（不發布）：過去 12 期，各回落門檻下「流動性合格＋回落達標」的檔數。
只用收盤行情，不查內部人持股。輸出每期一行 RESULT JSON。"""
from __future__ import annotations

import datetime as dt
import json
import statistics
import sys

from insider.http import Client
from insider.markets import screen
from insider.monthly import month_add, price_features, trading_days, window_start


def runs(last: dt.date, n: int) -> list[dt.date]:
    return [month_add(last.replace(day=1), -k).replace(day=16) for k in range(n - 1, -1, -1)]


def scan(market: str, rds: list[dt.date]):
    c = Client()
    days = trading_days(c, window_start(rds[0]), rds[-1], market)
    scr = screen(market)
    for rd in rds:
        win = [(d, mi) for d, mi in days if window_start(rd) <= d <= rd]
        f = price_features(win, {})
        liq = [v for v in f.values() if v["vol"] >= scr["avg_vol_min_lots"]
               and (not scr.get("avg_amt_min_wan") or (v.get("amt") or 0) >= scr["avg_amt_min_wan"])]
        dds = sorted(v["dd"] for v in liq)
        k30 = max(1, round(len(dds) * 0.3))
        print("RESULT " + json.dumps({
            "market": market, "run": rd.isoformat(), "days": len(win), "liquid": len(liq),
            "med_ch2m": round(statistics.median(v["ch2m"] for v in liq), 1),
            "med_dd": round(statistics.median(dds), 1),
            "dd18": sum(d <= -18 for d in dds), "dd12": sum(d <= -12 for d in dds), "dd8": sum(d <= -8 for d in dds),
            "p30_cut": dds[k30 - 1], "p30_n": k30}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    rds = runs(dt.date(2026, 12, 16), 12)
    for m in sys.argv[1:] or ["L", "O"]:
        scan(m, rds)
