"""回測統計（docs/06）：由 data/backtest/trades.csv 產生 reports/backtest_summary.json。

  python -m insider.backtest
每日追蹤結束時也會自動更新。樣本 < 30 只列數字並標「樣本不足」，不下結論；規則調整由 MY 決定。
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from pathlib import Path

from . import DISCLAIMER
from .util import DATA, ROOT, now_tw

HORIZONS = (5, 20, 60)
MIN_N = 30


def _f(s):
    try:
        return None if s in (None, "") else float(s)
    except ValueError:
        return None


def stats(rets: list[float], excess: list[float]) -> dict:
    n = len(rets)
    if n == 0:
        return {"n": 0}
    out = {"n": n, "mean": round(statistics.fmean(rets), 6), "median": round(statistics.median(rets), 6),
           "win_rate": round(sum(r > 0 for r in rets) / n, 4)}
    if excess:
        out["excess_mean"] = round(statistics.fmean(excess), 6)
        out["excess_win_rate"] = round(sum(e > 0 for e in excess) / len(excess), 4)
    if n >= 2:
        sd = statistics.stdev(rets)
        out["t"] = round(out["mean"] / (sd / math.sqrt(n)), 3) if sd > 0 else None
    if n < MIN_N:
        out["note"] = "樣本不足"
    return out


def load_trades(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_drawdowns(data: Path) -> dict[tuple, float]:
    """(cohort, code) → 入選時自高點回落%（來自 data/monthly/YYYY-MM.json）。"""
    out = {}
    for p in sorted((data / "monthly").glob("????-??*.json")):
        full = json.loads(p.read_text(encoding="utf-8"))
        for r in full.get("pool", []):
            if r.get("picked"):
                out[(full["cohort"], r["code"])] = r.get("dd")
    return out


def groups(trades: list[dict], dd: dict) -> dict[str, dict[str, callable]]:
    """分組名稱 → {子組: 判斷函式}。需要逐人分析欄位的分組，欄位全空時回傳 None（資料暫缺）。"""
    rank_in_cohort: dict[tuple, int] = {}
    by_c: dict[str, list] = {}
    for t in trades:
        by_c.setdefault(t["cohort"], []).append(t)
    for c, ts in by_c.items():
        for i, t in enumerate(sorted(ts, key=lambda x: -(_f(x["score"]) or 0))):
            rank_in_cohort[(c, t["code"])] = i + 1
    has = lambda k: any(t.get(k) not in (None, "") for t in trades)
    tier = lambda t: (t.get("tier") or "")[:2]
    g = {
        "型態": {p: (lambda t, p=p: t.get("pattern") == p) for p in ("連續加碼", "單月加碼", "增減互見")},
        "風險訊號": {"有設質上升或市場賣出": lambda t: t.get("pledge_up") == "true" or t.get("market_sale") == "true",
                 "無": lambda t: t.get("pledge_up") != "true" and t.get("market_sale") != "true"},
        "規模": {"S1–S3": lambda t: tier(t) in ("S1", "S2", "S3"), "S4–S5": lambda t: tier(t) in ("S4", "S5"),
               "S6–S7": lambda t: tier(t) in ("S6", "S7")},
        "分數": {"前半（分數較高）": lambda t: rank_in_cohort[(t["cohort"], t["code"])] <= len(by_c[t["cohort"]]) / 2,
               "後半": lambda t: rank_in_cohort[(t["cohort"], t["code"])] > len(by_c[t["cohort"]]) / 2},
        "跌深": {"回落 18–30%": lambda t: (dd.get((t["cohort"], t["code"])) or 0) > -30 and dd.get((t["cohort"], t["code"])) is not None,
               "回落 >30%": lambda t: (dd.get((t["cohort"], t["code"])) or 0) <= -30},
    }
    g["群聚"] = {"≥3 人": lambda t: (_f(t["cluster_n"]) or 0) >= 3, "2 人": lambda t: _f(t["cluster_n"]) == 2,
               "1 人": lambda t: _f(t["cluster_n"]) == 1} if has("cluster_n") else None
    g["例行性"] = {"opportunistic 為主": lambda t: (_f(t["routine_share"]) or 0) < 0.5,
                "routine／unknown": lambda t: (_f(t["routine_share"]) or 0) >= 0.5} if has("routine_share") else None
    g["增加來源"] = {"BUY 為主": lambda t: (_f(t["ci_share"]) or 0) <= 0.5,
                 "CI 為主": lambda t: (_f(t["ci_share"]) or 0) > 0.5} if has("ci_share") else None
    g["誰買"] = None  # 需 buyers 欄位逐期累積後再開（目前 trades.csv 只記群聚、例行、CI 占比）
    return g


def summarize(data: Path = DATA, reports: Path | None = None) -> dict:
    """上市、上櫃分開統計：reports/backtest_summary.json（上市）、reports/backtest_summary-otc.json（上櫃）。回傳上市結果。"""
    from .markets import market_of
    reports = reports or data.parent / "reports"
    everything = load_trades(data / "backtest/trades.csv")
    out = None
    for m, fname in (("L", "backtest_summary.json"), ("O", "backtest_summary-otc.json")):
        subset = [t for t in everything if market_of(t["cohort"]) == m]
        if m == "O" and not subset:
            continue
        res = _summarize(subset, data, m)
        reports.mkdir(parents=True, exist_ok=True)
        (reports / fname).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        out = out or res
    return out


def _summarize(all_trades: list[dict], data: Path, market: str) -> dict:
    is_shadow = lambda t: t["cohort"].endswith("-v2")
    trades = [t for t in all_trades if not is_shadow(t)]      # 正式名單
    shadow = [t for t in all_trades if is_shadow(t)]          # v2 對照名單
    dd = load_drawdowns(data)

    def block(ts):
        out = {}
        for h in HORIZONS:
            rets = [_f(t[f"ret_{h}d"]) for t in ts if _f(t[f"ret_{h}d"]) is not None]
            exc = [_f(t[f"excess_{h}d"]) for t in ts if _f(t[f"excess_{h}d"]) is not None]
            out[f"{h}d"] = stats(rets, exc)
        closed = [t for t in ts if t["status"] == "closed"]
        ws = [_f(t["ret_60d_with_stop"]) for t in closed if _f(t["ret_60d_with_stop"]) is not None]
        out["60d_with_stop"] = stats(ws, [])
        return out

    summary = {"generated_at": now_tw().isoformat(timespec="seconds"), "market": market, "trades": len(trades),
               "open": sum(t["status"] == "open" for t in trades), "closed": sum(t["status"] == "closed" for t in trades),
               "cohorts": sorted({t["cohort"] for t in trades}), "overall": block(trades), "groups": {},
               "principle": "樣本少於 30 只列數字不下結論；累積 6～12 期後才提出規則檢討建議，是否調整由 MY 決定。",
               "disclaimer": DISCLAIMER}
    for name, subs in groups(trades, dd).items():
        if subs is None:
            summary["groups"][name] = "資料暫缺（逐人分析上線後才有此欄位）"
            continue
        summary["groups"][name] = {k: block([t for t in trades if fn(t)]) for k, fn in subs.items()}
    if shadow:
        sc = {t["cohort"].removesuffix("-v2") for t in shadow}
        summary["groups"]["版本對照（同期）"] = {
            "正式（v3）": block([t for t in trades if t["cohort"] in sc]),
            "對照（v2 同檔數）": block(shadow)}
    return summary


def main(argv=None) -> int:
    s = summarize()
    print(json.dumps({"trades": s["trades"], "open": s["open"], "closed": s["closed"],
                      "overall_5d": s["overall"]["5d"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
