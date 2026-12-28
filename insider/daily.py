"""每日追蹤（docs/04）＋回測交易紀錄（docs/06 trades.csv）。

用法：
  python -m insider.daily --date 2026-12-18
  python -m insider.daily --backfill 2026-12-18 --date 2026-12-26   # 逐日回補
  python -m insider.daily --date 2026-12-18 --raw-dir tests/fixtures --offline

規則：
- 非交易日（MI_INDEX 無資料）直接結束、不寫檔。
- 當日 data/daily/YYYY-MM-DD.csv 已存在就跳過（除非 --force），讓多個觸發排程重複執行也安全。
- 任何數字只來自實際抓到的資料；抓不到的欄位留空並在 note 寫「資料暫缺」。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import logging
import re
import sys
import time
from pathlib import Path

from .http import Client, FetchError
from .markets import MARKETS, market_of
from .sources import mops, tpex, twse
from .util import DATA, data_day, now_tw, parse_date

log = logging.getLogger("insider.daily")

TRACK_DAYS = 60
STOP_RATIO, WATCH_RATIO = 0.90, 0.95

DAILY_FIELDS = ["date", "code", "name", "cohort", "market", "bench", "open", "high", "low", "close", "chg", "chg_pct",
                "vol_lots", "foreign_lots", "trust_lots", "base_close", "base_date", "cum_ret",
                "taiex_cum_ret", "excess_ret", "day_n", "max_ret", "min_ret", "stop_flag",
                "insider_sell_flag", "note"]
INDEX_FIELDS = ["date", "taiex_close", "taiex_chg_pct", "tpex_close", "tpex_chg_pct"]
TRANSFER_FIELDS = ["date", "market", "code", "name", "role", "person", "method", "market_sale", "shares_own",
                   "shares_trust", "shares_total", "period", "change_status"]
TRADE_FIELDS = ["cohort", "code", "name", "tier", "score", "rules_version", "base_date", "base_close",
                "pattern", "cluster_n", "routine_share", "ci_share", "pledge_up", "market_sale",
                "stop_hit_day", "ret_5d", "ret_20d", "ret_60d", "taiex_5d", "taiex_20d", "taiex_60d",
                "excess_5d", "excess_20d", "excess_60d", "max_drawdown_60d", "ret_60d_with_stop", "status"]


class Paths:
    def __init__(self, data: Path = DATA, logs: Path | None = None):
        self.data = Path(data)
        self.picks = self.data / "picks"
        self.daily = self.data / "daily"
        self.transfers = self.data / "transfers"
        self.backtest = self.data / "backtest"
        self.logs = Path(logs) if logs else self.data.parent / "logs"


# ---------------- 讀寫工具 ----------------
def _read_csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _write_csv(p: Path, fields: list[str], rows: list[dict]):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _fmt(r.get(k)) for k in fields})


def _fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.6f}".rstrip("0").rstrip(".") if abs(v) < 1 else f"{v:.4f}".rstrip("0").rstrip(".")
    return v


def _f(s) -> float | None:
    try:
        return None if s in (None, "") else float(s)
    except ValueError:
        return None


def load_cohorts(paths: Paths) -> list[dict]:
    """正式名單（data/picks/YYYY-MM.json）＋ v2 對照名單（data/shadow/YYYY-MM_v2.json，期別 YYYY-MM-v2）。"""
    out = []
    for p in sorted(paths.picks.glob("*.json")):
        if re.fullmatch(r"\d{4}-\d{2}(-otc)?\.json", p.name):
            out.append(json.loads(p.read_text(encoding="utf-8")))
    for p in sorted((paths.data / "shadow").glob("*_v2.json")):
        out.append(json.loads(p.read_text(encoding="utf-8")))
    return out


def load_index(paths: Paths) -> dict[str, dict]:
    return {r["date"]: r for r in _read_csv(paths.daily / "index.csv")}


def load_history(paths: Paths, before: str) -> dict[tuple, list[dict]]:
    """(cohort, code) → 該檔在 before 之前的每日列（依日期排序）。"""
    hist: dict[tuple, list[dict]] = {}
    for p in sorted(paths.daily.glob("????-??-??.csv")):
        if p.stem >= before:
            continue
        for r in _read_csv(p):
            hist.setdefault((r["cohort"], r["code"]), []).append(r)
    return hist


# ---------------- 核心計算（純函式，方便測試） ----------------
def build_rows(date: str, cohorts: list[dict], prices: dict, t86: dict | None, index: dict[str, dict],
               taiex_close: float | None, history: dict, transfers: list[dict] | None,
               bench_key: str = "taiex_close") -> list[dict]:
    """bench_key：比較基準（上市 taiex_close＝加權指數；上櫃 tpex_close＝櫃買指數）。欄名 taiex_cum_ret 沿用，意義為「大盤基準同期報酬」。"""
    trading_days = sorted(set(index) | {date})
    sells: dict[str, list[dict]] = {}
    for t in transfers or []:
        if t["market_sale"]:
            sells.setdefault(t["code"], []).append(t)

    rows = []
    for c in cohorts:
        for p in c["picks"]:
            base_date = p.get("base_date") or c["selected_on"]
            if date <= base_date:
                continue
            day_n = sum(1 for d in trading_days if base_date < d <= date)
            prev = history.get((c["cohort"], p["code"]), [])
            if prev and int(prev[-1]["day_n"]) >= TRACK_DAYS:
                continue  # 已結案
            notes = []
            q = prices.get(p["code"])
            base_close = p["base_close"]
            row = {"date": date, "code": p["code"], "name": p["name"], "cohort": c["cohort"],
                   "market": market_of(c["cohort"]), "bench": MARKETS[market_of(c["cohort"])]["bench"],
                   "base_close": base_close, "base_date": base_date, "day_n": day_n}
            if q and q.get("close") is not None:
                row.update({k: q.get(k) for k in ("open", "high", "low", "close", "chg", "chg_pct", "vol_lots")})
                row["cum_ret"] = round(q["close"] / base_close - 1, 6)
            else:
                notes.append("行情資料暫缺（可能停牌）")
            if t86 is None:
                notes.append("法人資料暫缺")
            else:
                inst = t86.get(p["code"])
                if inst:
                    row["foreign_lots"], row["trust_lots"] = inst["foreign_lots"], inst["trust_lots"]
                else:
                    row["foreign_lots"], row["trust_lots"] = 0, 0  # T86 未列＝當日無法人買賣超
            base_idx = _f((index.get(base_date) or {}).get(bench_key))
            if base_idx and taiex_close:
                row["taiex_cum_ret"] = round(taiex_close / base_idx - 1, 6)
            else:
                notes.append("加權指數基準暫缺")
            if row.get("cum_ret") is not None and row.get("taiex_cum_ret") is not None:
                row["excess_ret"] = round(row["cum_ret"] - row["taiex_cum_ret"], 6)
            rets = [_f(r["cum_ret"]) for r in prev if _f(r.get("cum_ret")) is not None]
            if row.get("cum_ret") is not None:
                rets.append(row["cum_ret"])
            if rets:
                row["max_ret"], row["min_ret"] = max(rets), min(rets)
            close = row.get("close")
            if close is not None:
                if close <= base_close * STOP_RATIO:
                    row["stop_flag"] = "STOP"
                elif close <= base_close * WATCH_RATIO:
                    row["stop_flag"] = "WATCH"
            if transfers is None:
                notes.append("轉讓日報暫缺")
            elif p["code"] in sells:
                row["insider_sell_flag"] = "SELL"
                for t in sells[p["code"]]:
                    notes.append(f"申報市場賣出：{t['role']} {t['person']} {round(t['shares_total'] / 1000):,} 張（{t['method']}，{t['period']}）")
            if day_n >= TRACK_DAYS:
                notes.append("第 60 個交易日，結案")
            row["note"] = "；".join(notes)
            rows.append(row)
    return rows


def rebuild_trades(paths: Paths, cohorts: list[dict], index: dict[str, dict]) -> list[dict]:
    """由全部每日檔重建 trades.csv（冪等）。"""
    hist = load_history(paths, before="9999-99-99")
    out = []
    for c in cohorts:
        mp = paths.data / "monthly" / f"{c['cohort'].removesuffix('-v2')}.json"   # 上櫃：YYYY-MM-otc.json
        persons = {}
        if mp.exists():
            persons = {r["code"]: r.get("person") for r in json.loads(mp.read_text(encoding="utf-8"))["pool"] if r.get("person")}
        for p in c["picks"]:
            pa = persons.get(p["code"]) or {}
            rows = hist.get((c["cohort"], p["code"]), [])
            by_n = {int(r["day_n"]): r for r in rows}
            base_date = p.get("base_date") or c["selected_on"]
            pl = p.get("pledge_pct") or []
            t = {"cohort": c["cohort"], "code": p["code"], "name": p["name"], "tier": p.get("tier"),
                 "score": p.get("score"), "rules_version": c.get("rules_version"), "base_date": base_date,
                 "base_close": p["base_close"], "pattern": p.get("pattern"),
                 "cluster_n": p.get("cluster_n") if p.get("cluster_n") is not None else pa.get("cluster_n"),
                 "routine_share": p.get("routine_share") if p.get("routine_share") is not None else pa.get("routine_share"),
                 "ci_share": p.get("ci_share") if p.get("ci_share") is not None else pa.get("ci_share"),
                 "pledge_up": (pl[-1] > pl[0]) if len(pl) >= 2 and None not in (pl[0], pl[-1]) else None,
                 "market_sale": any(r.get("insider_sell_flag") == "SELL" for r in rows)}
            for n in (5, 20, 60):
                r = by_n.get(n)
                if r:
                    t[f"ret_{n}d"] = _f(r.get("cum_ret"))
                    t[f"taiex_{n}d"] = _f(r.get("taiex_cum_ret"))
                    t[f"excess_{n}d"] = _f(r.get("excess_ret"))
            stop_rows = [r for r in rows if r.get("stop_flag") == "STOP"]
            if stop_rows:
                t["stop_hit_day"] = int(stop_rows[0]["day_n"])
            # 60 日內最大回撤：以入選價為起點的收盤序列，峰值到谷底
            closes = [p["base_close"]] + [_f(r["close"]) for r in rows if int(r["day_n"]) <= TRACK_DAYS and _f(r.get("close"))]
            peak, mdd = closes[0], 0.0
            for x in closes:
                peak = max(peak, x)
                mdd = min(mdd, x / peak - 1)
            t["max_drawdown_60d"] = round(mdd, 6) if len(closes) > 1 else None
            closed = TRACK_DAYS in by_n
            if closed:
                t["ret_60d_with_stop"] = (_f(stop_rows[0]["cum_ret"]) if stop_rows else t.get("ret_60d"))
            t["status"] = "closed" if closed else "open"
            out.append(t)
    _write_csv(paths.backtest / "trades.csv", TRADE_FIELDS, out)
    return out


# ---------------- 執行一天 ----------------
def run_day(d: dt.date, client: Client, paths: Paths, force: bool = False) -> dict:
    date = d.isoformat()
    t0 = time.monotonic()
    out_csv = paths.daily / f"{date}.csv"
    status = {"date": date, "job": "daily", "started_at": now_tw().isoformat(timespec="seconds")}
    if out_csv.exists() and not force:
        status["result"] = "skip_exists"
        return status

    try:
        mi = twse.parse_mi_index(twse.fetch_mi_index(client, d))
    except FetchError as e:
        status.update(result="error", error=str(e))
        return status
    if mi is None:
        status["result"] = "non_trading_day"
        return status
    status["mi_rows"] = mi["n_rows"]

    try:
        t86 = twse.parse_t86(twse.fetch_t86(client, d))
    except FetchError as e:
        t86, status["t86_error"] = None, str(e)

    # 全市場事前轉讓日報：上市 SY、上櫃 OY（各自失敗不影響另一個）
    transfers = {"L": None, "O": None}
    for m in ("L", "O"):
        try:
            rows_t = mops.parse_t56sb12(mops.fetch_t56sb12(client, d, report=MARKETS[m]["report"]))
            for r in rows_t:
                r["market"] = m
            transfers[m] = rows_t
            status[f"transfers_{m}"] = len(rows_t)
        except FetchError as e:
            status[f"t56sb12_{m}_error"] = str(e)
    if transfers["L"] is not None or transfers["O"] is not None:
        _write_csv(paths.transfers / f"{date}.csv", TRANSFER_FIELDS, (transfers["L"] or []) + (transfers["O"] or []))

    index = load_index(paths)
    taiex = mi["taiex"] or {}
    row_i = index.get(date, {"date": date})
    if taiex.get("close") is not None:
        row_i.update(taiex_close=taiex["close"], taiex_chg_pct=taiex.get("chg_pct"))
    else:
        status["taiex_error"] = "MI_INDEX 無加權指數"
    index[date] = row_i
    try:   # 櫃買指數（月查詢，順便補齊同月缺的日子）
        for k, v in tpex.parse_index_month(tpex.fetch_index_month(client, d)).items():
            if k == date or k in index:
                index.setdefault(k, {"date": k}).update(tpex_close=v["close"], tpex_chg_pct=v["chg_pct"])
    except FetchError as e:
        status["tpex_index_error"] = str(e)
    _write_csv(paths.daily / "index.csv", INDEX_FIELDS, [index[k] for k in sorted(index)])

    cohorts = load_cohorts(paths)
    coh_l = [c for c in cohorts if market_of(c["cohort"]) == "L"]
    coh_o = [c for c in cohorts if market_of(c["cohort"]) == "O"]
    history = load_history(paths, before=date)
    rows = build_rows(date, coh_l, mi["prices"], t86, index, taiex.get("close"), history, transfers["L"])
    if coh_o:
        try:
            q = tpex.parse_quotes(tpex.fetch_quotes(client, d)) or {"prices": {}}
            status["tpex_rows"] = q.get("n_rows")
        except FetchError as e:
            q, status["tpex_quotes_error"] = {"prices": {}}, str(e)
        try:
            ins = tpex.parse_insti(tpex.fetch_insti(client, d))
        except FetchError as e:
            ins, status["tpex_insti_error"] = None, str(e)
        rows += build_rows(date, coh_o, q["prices"], ins, index, _f(index[date].get("tpex_close")), history,
                           transfers["O"], bench_key="tpex_close")
    _write_csv(out_csv, DAILY_FIELDS, rows)
    trades = rebuild_trades(paths, cohorts, index)
    from .backtest import summarize
    summarize(paths.data)
    status.update(result="ok", tracked=len(rows), trades_open=sum(t["status"] == "open" for t in trades),
                  sec=round(time.monotonic() - t0, 1))
    return status


def _write_log(paths: Paths, date: str, status: dict, stats: list):
    paths.logs.mkdir(parents=True, exist_ok=True)
    p = paths.logs / f"{date}.json"
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    old.append({**status, "requests": stats})
    p.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="每日追蹤")
    ap.add_argument("--date", help="YYYY-MM-DD，預設今天；台灣時間 15:00 前為前一天")
    ap.add_argument("--backfill", help="從此日回補到 --date（含）")
    ap.add_argument("--raw-dir", help="原始回應目錄（離線／備援）")
    ap.add_argument("--offline", action="store_true", help="只讀 --raw-dir，不連網")
    ap.add_argument("--force", action="store_true", help="當日檔已存在仍重算")
    ap.add_argument("--data-dir", default=str(DATA))
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    end = parse_date(a.date) if a.date else data_day()
    start = parse_date(a.backfill) if a.backfill else end
    paths = Paths(Path(a.data_dir))
    rc = 0
    d = start
    while d <= end:
        if d.weekday() < 5:
            client = Client(raw_dir=Path(a.raw_dir) if a.raw_dir else None, offline=a.offline)
            st = run_day(d, client, paths, force=a.force)
            print(json.dumps(st, ensure_ascii=False))
            if st["result"] != "skip_exists":
                _write_log(paths, d.isoformat(), st, client.stats)
            if st["result"] == "error":
                rc = 1
        d += dt.timedelta(days=1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
