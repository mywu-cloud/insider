"""研究用（不發布）：過去 12 期，各回落門檻下「流動性合格＋回落達標＋內部人本人持股 M0→M1 增加」的檔數與逐檔明細。
觀測站只能單執行緒，上市、上櫃依序執行。
輸出：每期一行 RESULT JSON（log）；逐檔明細寫入 --out 目錄的 detail_<市場>.csv 與 summary.jsonl。"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
from pathlib import Path

from insider.http import Client
from insider.markets import screen
from insider.monthly import add_dd_pct, insider_month, insider_months, month_add, price_features, trading_days, window_start

DATA = Path("data")
FIELDS = ["市場", "期別", "執行日", "股價區間起", "代號", "名稱", "區間末收盤", "回落%", "回落百分位", "區間漲跌%",
          "日均量(張)", "日均成交金額(萬元)", "回落≥18%", "回落≥12%", "回落≥8%", "前30%", "聯集",
          "內部人本人持股M0(張)", "內部人本人持股M1(張)", "增減(張)", "M0月", "M1月", "內部人持股增加",
          "階梯式採用門檻", "階梯式候選"]


def runs(last: dt.date, n: int) -> list[dt.date]:
    return [month_add(last.replace(day=1), -k).replace(day=16) for k in range(n - 1, -1, -1)]


def lots(h):
    return None if h is None else round(h["self"])


def scan(market: str, rds: list[dt.date], out: Path, pct: float = 0.30):
    c = Client()
    days = trading_days(c, window_start(rds[0]), rds[-1], market)
    scr = screen(market)
    steps = scr.get("drawdown_steps") or [-18, -12, -8]
    need = math.ceil(scr["n_picks"] * scr.get("min_cand_ratio", 1.5))
    f_csv = (out / f"detail_{market}.csv").open("w", encoding="utf-8-sig", newline="")
    w = csv.writer(f_csv)
    w.writerow(FIELDS)
    for rd in rds:
        win = [(d, mi) for d, mi in days if window_start(rd) <= d <= rd]
        f = price_features(win, {})
        liq = {k: v for k, v in f.items() if v["vol"] >= scr["avg_vol_min_lots"]
               and (not scr.get("avg_amt_min_wan") or (v.get("amt") or 0) >= scr["avg_amt_min_wan"])}
        add_dd_pct(liq)
        dds = sorted(v["dd"] for v in liq.values())
        cut = dds[max(1, round(len(dds) * pct)) - 1]
        pool = sorted(k for k, v in liq.items() if v["dd"] <= -8 or v["dd"] <= cut)
        m0, _, m1 = insider_months(rd)
        fail0 = sum(1 for s in c.stats if not s.get("ok"))
        hold, up = {}, set()
        for code in pool:
            h1 = insider_month(c, code, m1, None, DATA)
            h0 = insider_month(c, code, m0, None, DATA) if h1 else None
            hold[code] = (h0, h1)
            if h1 and h0 and h1["self"] > h0["self"]:
                up.add(code)
        cnt = lambda cond: (sum(1 for k in liq if cond(liq[k]["dd"])), sum(1 for k in up if cond(liq[k]["dd"])))
        used = steps[-1]
        for th in steps:
            if cnt(lambda d: d <= th)[1] >= need:
                used = th
                break
        for code in pool:
            v, (h0, h1) = liq[code], hold[code]
            a, b = lots(h0), lots(h1)
            w.writerow([market, rd.strftime("%Y-%m"), rd.isoformat(), window_start(rd).isoformat(), code, v["name"],
                        v["close"], v["dd"], v["dd_pct"], v["ch2m"], v["vol"], v.get("amt"),
                        *["Y" if x else "" for x in (v["dd"] <= -18, v["dd"] <= -12, v["dd"] <= -8, v["dd"] <= cut,
                                                      v["dd"] <= -18 or v["dd"] <= cut)],
                        "資料暫缺" if a is None else a, "資料暫缺" if b is None else b,
                        "" if a is None or b is None else b - a, str(m0)[:7], str(m1)[:7], "Y" if code in up else "",
                        f"{-used}%", "Y" if code in up and v["dd"] <= used else ""])
        res = {"market": market, "run": rd.isoformat(), "liquid": len(liq), "p30_cut": cut,
               "dd18": cnt(lambda d: d <= -18), "dd12": cnt(lambda d: d <= -12), "dd8": cnt(lambda d: d <= -8),
               "p30": cnt(lambda d: d <= cut), "union": cnt(lambda d: d <= -18 or d <= cut),
               "step_used": used, "step_cand": cnt(lambda d: d <= used)[1], "need": need,
               "fetch_fail": sum(1 for s in c.stats if not s.get("ok")) - fail0}
        line = json.dumps(res, ensure_ascii=False)
        print("RESULT " + line, flush=True)
        with (out / "summary.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        f_csv.flush()
    f_csv.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("markets", nargs="*", default=["L", "O"])
    ap.add_argument("--out", default="data/research/insider-scan-2026-12")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.jsonl").unlink(missing_ok=True)
    rds = runs(dt.date(2026, 12, 16), 12)
    for m in a.markets:
        scan(m, rds, out)
