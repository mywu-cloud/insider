"""月報選股（docs/03，v2「全體合計」版本）。

用法：
  python -m insider.monthly --date 2027-01-16              # 正式執行（每月 16 日）
  python -m insider.monthly --date 2027-01-16 --raw-dir data/raw --offline
  python -m insider.monthly --prototype reference/prototype_2026-12-17 --cohort 2026-12 --dry-run   # 以原型資料重跑

流程：股價區間行情 → 跌深池 → 內部人 M0/M1 → 候選池 → 補 Mm、基本面、估值、轉讓 → 評分 → 剔除 → 取 20 檔。
已發布的 data/picks/YYYY-MM.json 不覆寫（除非 --force）。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import logging
import sys
from collections import Counter
from pathlib import Path

import yaml

from . import DISCLAIMER
from .analysis import holdings, prototype_io, scoring, texts
from .http import Client, FetchError
from .markets import MARKETS, cohort_id, current_name, market_of, screen
from .sources import mops, openapi, tpex, twse
from .util import DATA, ROOT, now_tw, parse_date, roc_year

log = logging.getLogger("insider.monthly")


# ---------------- 日期 ----------------
def month_add(d: dt.date, n: int) -> dt.date:
    y, m = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m + 1, 1)


def insider_months(run: dt.date) -> list[dt.date]:
    """[M0, Mm, M1]（每月 1 日表示）；M1＝執行日的上個月。"""
    m1 = month_add(run.replace(day=1), -1)
    return [month_add(m1, -2), month_add(m1, -1), m1]


def roc_ym(d: dt.date) -> str:
    return f"{roc_year(d)}/{d.month:02d}"


def window_start(run: dt.date) -> dt.date:
    m = month_add(run.replace(day=1), -2)
    day = min(run.day, 28)
    return m.replace(day=day)


# ---------------- 選股（純函式） ----------------
def select(scored: list[dict], n: int = 20, extra_excl: dict | None = None) -> dict:
    pool = sorted(scored, key=lambda r: -r["score"])  # 穩定排序：同分維持輸入順序（代號）
    extra_excl = extra_excl or {}
    for r in pool:
        r["excluded"] = extra_excl.get(r["code"]) or scoring.auto_exclude(r)
    picks = [r for r in pool if not r["excluded"]][:n]
    sel = {p["code"] for p in picks}
    for i, r in enumerate(picks):
        r["rank"] = i + 1
    for r in pool:
        r["picked"] = r["code"] in sel
        r["dir_disp"] = ">100%（法人多席重複揭露）" if r["dir_pct"] > 100 else f"{r['dir_pct']:.1f}%"
    return {"picks": picks, "pool": pool}


def funnel_stats(res: dict, all_n: int, deep_n: int) -> dict:
    pool, picks = res["pool"], res["picks"]
    return {"all": all_n, "deep": deep_n, "cand": len(pool), "picked": len(picks),
            "pattern": dict(Counter(r["pattern"] for r in pool)),
            "pick_pattern": dict(Counter(r["pattern"] for r in picks)),
            "tiers": dict(Counter(r["tier"] for r in picks)),
            "pl_up": sum(1 for r in pool if r["plr"][2] - r["plr"][0] >= 5),
            "sell": sum(1 for r in pool if r["tr_m"] > 0)}


def load_themes() -> dict:
    p = ROOT / "config/themes.yaml"
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}


def diff_prev(picks: list[dict], prev: dict | None, pool: list[dict]) -> dict:
    if not prev:
        return {"new": [], "out": [], "prev_cohort": None}
    pc = {p["code"] for p in picks}
    pv = [p["code"] for p in prev["picks"]]
    by = {r["code"]: r for r in pool}
    out = []
    for p in prev["picks"]:
        if p["code"] in pc:
            continue
        r = by.get(p["code"])
        why = ("不在本期候選池（未跌深或內部人未增持）" if r is None else
               (r["excluded"] or f"排名第 {sorted(pool, key=lambda x: -x['score']).index(r) + 1}（{r['score']} 分）"))
        out.append(f"{p['code']} {p['name']}：{why}")
    return {"prev_cohort": prev["cohort"],
            "new": [f"{p['code']} {p['name']}" for p in picks if p["code"] not in pv], "out": out}


def build_doc(cohort: str, run: dt.date, base_date: str, months: list[str], window: list[str],
              res: dict, funnel: dict, ctx: dict, prev: dict | None, rules: str = scoring.RULES_VERSION) -> tuple[dict, dict]:
    themes = load_themes()
    curated = themes.get("notes", {}).get(cohort, {})
    picks_out = []
    for r in res["picks"]:
        r["theme"] = themes.get("themes", {}).get(r["code"]) or r.get("ind") or "資料暫缺"
        r["reasons"] = texts.reasons(r, ctx)
        r["core"] = texts.core(r)
        r["auto_notes"] = texts.auto_notes(r)
        r["note"] = curated.get(r["code"]) or "；".join(r["auto_notes"])
        picks_out.append({
            "rank": r["rank"], "code": r["code"], "name": r["name"], "theme": r["theme"], "tier": r["tier"],
            "score": r["score"], "pattern": r["pattern"], "base_date": base_date, "base_close": r["close"],
            "insider_lots": r["h"], "pledge_pct": r["plr"], "d_lots": r["d_lots"], "eq_pct": round(r["eq_pct"], 3),
            "note": r["note"], "adj_lots": (r.get("person") or {}).get("adj_lots"),
            "sources": (r.get("person") or {}).get("sources") or {"BUY": None, "XR": None, "CI": None, "ESO": None, "NEW": None},
            "buyers": (r.get("person") or {}).get("buyers"), "cluster_n": (r.get("person") or {}).get("cluster_n"),
            "routine_share": (r.get("person") or {}).get("routine_share"), "ci_share": (r.get("person") or {}).get("ci_share"),
            "alt": r.get("alt"),
        })
    doc = {"cohort": cohort, "selected_on": base_date, "insider_months": months, "price_window": window,
           "rules_version": rules, "funnel": funnel, "picks": picks_out,
           "excluded": [{"code": r["code"], "name": r["name"], "score": r["score"], "reason": r["excluded"]}
                        for r in res["pool"] if r["excluded"]],
           "disclaimer": DISCLAIMER}
    full = {"cohort": cohort, "ctx": ctx, "funnel": funnel, "diff": diff_prev(res["picks"], prev, res["pool"]),
            "pool": res["pool"], "generated_at": now_tw().isoformat(timespec="seconds"), "disclaimer": DISCLAIMER}
    return doc, full


# ---------------- 資料蒐集（連網／raw） ----------------
def day_quotes(c: Client, d: dt.date, market: str = "L") -> dict | None:
    if market == "O":
        return tpex.parse_quotes(tpex.fetch_quotes(c, d))
    return twse.parse_mi_index(twse.fetch_mi_index(c, d))


def day_insti(c: Client, d: dt.date, market: str = "L") -> dict | None:
    if market == "O":
        return tpex.parse_insti(tpex.fetch_insti(c, d))
    return twse.parse_t86(twse.fetch_t86(c, d))


def trading_days(c: Client, start: dt.date, end: dt.date, market: str = "L") -> list[tuple[dt.date, dict]]:
    """區間內交易日收盤行情。回應為空＝休市；連線失敗會在最後重試一輪，仍失敗就中止
    （不可把抓不到的交易日當成休市，否則回落幅度與日均量會失真）。"""
    out, failed, d = {}, [], start
    while d <= end:
        if d.weekday() < 5:
            try:
                mi = day_quotes(c, d, market)
                if mi:
                    out[d] = mi
            except FetchError as e:
                if getattr(c, "offline", False):
                    log.info("%s 離線無資料，視為休市", d)
                else:
                    log.warning("%s 收盤行情失敗，稍後重試：%s", d, e)
                    failed.append(d)
        d += dt.timedelta(days=1)
    if failed:
        c.sleep(60)
        for d in failed:
            mi = day_quotes(c, d, market)  # 再失敗就拋出 FetchError，本市場月報中止
            if mi:
                out[d] = mi
    return sorted(out.items())


def add_dd_pct(liquid: dict[str, dict]) -> None:
    """dd_pct：回落幅度勝過多少百分比的流動性合格股票（0～100，跌最深＝100）。v3 跌深計分用。"""
    n = len(liquid)
    for v in liquid.values():
        v["dd_pct"] = round(sum(1 for w in liquid.values() if w["dd"] > v["dd"]) / n * 100, 1) if n > 1 else 0.0


def price_features(days: list[tuple[dt.date, dict]], t86s: dict[dt.date, dict]) -> dict[str, dict]:
    """區間內每檔：close（最後一日）、ch2m、dd（相對區間最高價）、vol（日均張）、法人區間與近 10 日合計、週收盤。"""
    codes = set().union(*(set(mi["prices"]) for _, mi in days)) if days else set()
    last10 = [d for d, _ in days][-10:]
    feats = {}
    for code in codes:
        series = [(d, mi["prices"][code]) for d, mi in days if code in mi["prices"] and mi["prices"][code]["close"] is not None]
        if not series or len(series) < len(days) // 2:  # 區間內交易不到一半（新上市／長期停牌）不列入
            continue
        first, last = series[0][1], series[-1][1]
        hi = max((q["high"] or q["close"]) for _, q in series)
        vols = [q["vol_lots"] or 0 for _, q in series]
        amts = [q.get("amt_wan") for _, q in series if q.get("amt_wan") is not None]
        f_all = sum((t86s.get(d) or {}).get(code, {}).get("foreign_lots") or 0 for d, _ in series)
        i_all = sum((t86s.get(d) or {}).get(code, {}).get("trust_lots") or 0 for d, _ in series)
        f10 = sum((t86s.get(d) or {}).get(code, {}).get("foreign_lots") or 0 for d in last10)
        i10 = sum((t86s.get(d) or {}).get(code, {}).get("trust_lots") or 0 for d in last10)
        wk: dict[tuple, float] = {}
        for d, q in series:
            wk[d.isocalendar()[:2]] = q["close"]
        feats[code] = {"code": code, "name": last["name"], "close": last["close"],
                       "ch2m": round((last["close"] / first["close"] - 1) * 100, 1),
                       "dd": round((last["close"] / hi - 1) * 100, 1), "vol": round(sum(vols) / len(vols)),
                       "amt": round(sum(amts) / len(amts)) if amts else None,
                       "f2m": f_all, "i2m": i_all, "f10": f10, "i10": i10, "wk": list(wk.values())[-10:]}
    return feats


def load_transfers(c: Client, paths_data: Path, start: dt.date, end: dt.date, market: str = "L") -> list[dict]:
    rows, d = [], start
    tdir = paths_data / "transfers"
    while d <= end:
        if d.weekday() < 5:
            p = tdir / f"{d}.csv"
            if p.exists():
                with p.open(encoding="utf-8") as f:
                    for r in csv.DictReader(f):
                        if (r.get("market") or "L") != market:
                            continue
                        r["market_sale"] = r["market_sale"] == "true"
                        r["shares_total"] = int(r["shares_total"] or 0)
                        rows.append(r)
            else:
                try:
                    rows += mops.parse_t56sb12(mops.fetch_t56sb12(c, d, report=MARKETS[market]["report"]))
                except FetchError as e:
                    log.warning("%s 轉讓日報失敗：%s", d, e)
        d += dt.timedelta(days=1)
    return rows


def transfer_summary(rows: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rows:
        e = out.setdefault(r["code"], {"m": 0, "nm": 0, "chair_m": 0, "items": []})
        lots = round(r["shares_total"] / 1000)
        e["m" if r["market_sale"] else "nm"] += lots
        if r["market_sale"] and "董事長" in (r.get("role") or ""):
            e["chair_m"] = e.get("chair_m", 0) + lots
        md = r["date"][5:].replace("-", "/")
        e["items"].append(f"{md} {r['role']} {r['method']} {lots:,} 張")
    for e in out.values():
        e["det"] = "；".join(e.pop("items"))
    return out


def load_person_rows(paths_data: Path, code: str, ym: dt.date) -> list[dict] | None:
    """data/insider/YYYY-MM/CODE.json 的逐人列；沒有快取回傳 None。"""
    p = paths_data / "insider" / ym.strftime("%Y-%m") / f"{code}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))["rows"]


def insider_month(c: Client, code: str, ym: dt.date, latest: dict | None, paths_data: Path) -> dict | None:
    """單一公司單月董監持股（逐人）。latest＝openapi t187ap11 的最新月資料（若資料年月相符直接用）。"""
    tag = f"{roc_year(ym)}{ym.month:02d}"
    cached = load_person_rows(paths_data, code, ym)
    if cached is not None:
        return holdings.aggregate(cached) if cached else None
    if latest and latest.get(code, {}).get("ym") == tag:
        rows = latest[code]["rows"]
    else:
        try:
            rows = mops.parse_stapap1(mops.fetch_stapap1(c, code, roc_year(ym), ym.month))
        except FetchError as e:
            log.warning("%s %s stapap1 失敗：%s", code, tag, e)
            return None
    if not rows:
        return None
    p = paths_data / "insider" / ym.strftime("%Y-%m") / f"{code}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"code": code, "ym": roc_ym(ym), "fetched_at": now_tw().isoformat(timespec="seconds"),
                             "rows": holdings.person_rows(rows)}, ensure_ascii=False), encoding="utf-8")
    return holdings.aggregate(rows)


def load_events() -> dict:
    p = ROOT / "config/events.yaml"
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}


def xr_events(paths_data: Path, market: str = "L") -> dict[tuple, dict]:
    """(代號, 'YYYY-MM') → 除權事件。除權日所在月與次月都算（新股約除權後一個月內撥入，可能落在次月月報）。
    來源：data/events/twt49u_*.json。"""
    out: dict[tuple, dict] = {}
    pat, parse = ("tpex_exright_*.json", tpex.parse_exright_xr) if market == "O" else ("twt49u_*.json", twse.parse_twt49u_xr)
    for p in sorted((paths_data / "events").glob(pat)):
        for e in parse(json.loads(p.read_text(encoding="utf-8"))):
            if not e.get("date"):
                continue
            d = dt.date.fromisoformat(e["date"])
            for m in (d.replace(day=1), month_add(d, 1)):
                out.setdefault((e["code"], m.strftime("%Y-%m")), e)
    return out


def ensure_events(c: Client, paths_data: Path, start: dt.date, end: dt.date, market: str = "L"):
    """確保 data/events 有涵蓋 start～end 的除權息資料（上市 TWT49U、上櫃 exDailyQ）。"""
    ev = paths_data / "events"
    ev.mkdir(parents=True, exist_ok=True)
    name = f"{'tpex_exright' if market == 'O' else 'twt49u'}_{start:%Y%m}_{end:%Y%m}.json"
    if (ev / name).exists():
        return
    try:
        j = tpex.fetch_exright(c, start, end) if market == "O" else twse.fetch_twt49u(c, start, end)
        (ev / name).write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    except FetchError as e:
        log.warning("除權息資料失敗（%s）：%s", market, e)


def person_inputs(paths_data: Path, code: str, months: list[dt.date], run: dt.date, market: str = "L") -> dict | None:
    """逐人分析的輸入：[M0, Mm, M1] 逐人列、兩次轉換的配股率與現增事件、M1 往前 12 個月歷史。"""
    series = [load_person_rows(paths_data, code, m) for m in months]
    if any(x is None for x in series):
        return None
    xr = xr_events(paths_data, market)
    ev = load_events().get("ci", {})
    hist = [load_person_rows(paths_data, code, month_add(months[2], -k)) for k in range(11, -1, -1)]
    key = lambda m: m.strftime("%Y-%m")
    return {"series": series, "xr": [xr.get((code, key(m))) for m in months[1:]],
            "ci": [key(m) in [str(x["month"]) for x in ev.get(code, [])] for m in months[1:]], "history": hist}


def gather(run: dt.date, c: Client, paths_data: Path, market: str = "L") -> dict:
    months = insider_months(run)
    start = window_start(run)
    days = trading_days(c, start, run, market)
    if not days:
        raise FetchError("股價區間內沒有任何交易日資料")
    end_day = days[-1][0]
    t86s = {}
    for d, _ in days:
        try:
            t86s[d] = day_insti(c, d, market) or {}
        except FetchError as e:
            log.warning("%s T86 失敗：%s", d, e)
    feats = price_features(days, t86s)
    scr = screen(market)
    liquid = {k: v for k, v in feats.items() if v["vol"] >= scr["avg_vol_min_lots"]
              and (not scr.get("avg_amt_min_wan") or (v.get("amt") or 0) >= scr["avg_amt_min_wan"])}
    add_dd_pct(liquid)

    oa = (lambda n: tpex.fetch_openapi(c, n, run.isoformat())) if market == "O" else \
         (lambda n: openapi.fetch(c, f"{n}_L", run.isoformat()))
    try:  # 最新期董監持股只是加速用；抓不到就全部改查觀測站 stapap1
        latest = openapi.parse_t187ap11(oa("t187ap11"))
    except FetchError as e:
        log.warning("董監持股 OpenAPI 失敗，改用觀測站逐家查詢：%s", e)
        latest = None
    # 階梯式放寬：先用第一階（−18%），內部人增持候選不足 n_picks×min_cand_ratio 才放寬下一階
    steps = scr.get("drawdown_steps") or [scr["drawdown_max"]]
    need = math.ceil(scr["n_picks"] * scr.get("min_cand_ratio", 0))
    cand, reported, checked, step_log = {}, 0, set(), []
    for th in steps:
        deep = {k: v for k, v in liquid.items() if v["dd"] <= th}
        for code in sorted(set(deep) - checked):
            checked.add(code)
            h1 = insider_month(c, code, months[2], latest, paths_data)
            reported += h1 is not None
            h0 = insider_month(c, code, months[0], latest, paths_data) if h1 else None
            if h1 and h0 and h1["self"] > h0["self"]:
                cand[code] = [h0, None, h1]
        step_log.append({"drawdown": th, "deep": len(deep), "cand": len(cand)})
        log.info("全部 %d → 流動性 %d → 回落 ≥%d%% %d → 候選 %d（需 %d）", len(feats), len(liquid), -th, len(deep), len(cand), need)
        if len(cand) >= need:
            break
    dd_used = step_log[-1]["drawdown"]
    for code in sorted(cand):
        cand[code][1] = insider_month(c, code, months[1], latest, paths_data)
    log.info("候選 %d", len(cand))

    hist_months = [month_add(months[2], -k) for k in range(11, -1, -1)]  # M1−11 … M1
    for code in sorted(cand):
        for ym in hist_months:
            if load_person_rows(paths_data, code, ym) is None:
                insider_month(c, code, ym, latest, paths_data)

    basic = openapi.parse_t187ap03(oa("t187ap03"))
    rev = openapi.parse_t187ap05(oa("t187ap05"))
    eps = openapi.parse_t187ap14(oa("t187ap14"))
    bw = (tpex.parse_pe(tpex.fetch_pe(c, end_day)) if market == "O" else twse.parse_bwibbu(twse.fetch_bwibbu(c, end_day))) or {}
    trs = transfer_summary(load_transfers(c, paths_data, start, run, market))
    ensure_events(c, paths_data, hist_months[0], month_add(months[2], 1) - dt.timedelta(days=1), market)

    inputs, missing = [], []
    for code in sorted(cand):
        h = cand[code]
        b, f = basic.get(code), feats[code]
        if None in h or not b or not b.get("shares"):
            missing.append(code)
            continue
        e, rv, v = eps.get(code, {}), rev.get(code, {}), bw.get(code, {})
        opm = round(e["op"] / e["rev"] * 100, 1) if e.get("op") is not None and e.get("rev") else None
        inputs.append({**f, "ind": rv.get("industry") or "", "yoy": rv.get("yoy"), "cum": rv.get("cum_yoy"),
                       "eps": e.get("eps"), "opm": opm, "sh": round(b["shares"] / 1000),
                       "cap_yi": b["capital"] / 1e8 if b.get("capital") else None,
                       "yld": v.get("yield_pct"), "pe": v.get("pe"), "pb": v.get("pb"),
                       "hold": [(x["self"], x["pledged"], x["dir"]) for x in h],
                       "tr": trs.get(code, {"m": 0, "nm": 0, "det": ""})})
    rv_month = next((x["ym"] for x in rev.values() if x.get("ym")), "")
    q = next((x for x in eps.values() if x.get("q")), {})
    wk_last: dict[tuple, dt.date] = {}
    for d, _ in days:
        wk_last[d.isocalendar()[:2]] = d
    ctx = {"months": [f"{m.month}月" for m in months],
           "wk_labels": [f"{d.month:02d}/{d.day:02d}" for d in list(wk_last.values())[-10:]],
           "rev_month": f"{int(rv_month[-2:])} 月" if rv_month else "當月",
           "start": f"{start.month}/{start.day}", "eps_label": f"{q.get('year', '')} 年第 {q.get('q', '')} 季累計" if q else "最新季累計"}
    person_in = {code: person_inputs(paths_data, code, months, run, market) for code in sorted(cand)}
    return {"market": market, "inputs": inputs, "person": person_in, "all_n": len(feats), "deep_n": len(deep), "reported_n": reported,
            "liquid_n": len(liquid), "dd_used": dd_used, "dd_steps": step_log,
            "missing": missing, "ctx": ctx,
            "months": [roc_ym(m) for m in months], "window": [start.isoformat(), end_day.isoformat()],
            "base_date": end_day.isoformat()}


# ---------------- 主程式 ----------------
def score_all(g: dict, active: str | None = None) -> tuple[list[dict], str, dict]:
    """依 active 版本評分；另一版本並行計算，結果放在每檔的 'alt'（v2↔v3 對照）。"""
    from .analysis import person
    active = active or scoring.load_cfg().get("active", scoring.RULES_VERSION)
    pin = g.get("person") or {}
    v2 = [scoring.score_v2(x) for x in g["inputs"]]
    v3 = []
    for x in g["inputs"]:
        pi = pin.get(x["code"])
        if pi:
            pa = person.analyze(pi["series"], pi["xr"], pi["ci"], pi["history"])
            v3.append(scoring.score_v3(x, pa))
        else:
            v3.append(None)
    use_v3 = active == scoring.RULES_V3 and all(v3)
    main_ = v3 if use_v3 else v2
    alt_ = v2 if use_v3 else v3
    for r, a in zip(main_, alt_):
        if a is not None:
            r["alt"] = {"rules": scoring.RULES_VERSION if use_v3 else scoring.RULES_V3, "score": a["score"],
                        "pattern": a["pattern"], "pen": a["pen"]}
            if not use_v3:
                r["person"] = a.get("person")
                r["adj_lots"] = a.get("adj_lots")
    info = {"active": scoring.RULES_V3 if use_v3 else scoring.RULES_VERSION,
            "v3_available": sum(1 for x in v3 if x), "v3_missing": [x["code"] for x, y in zip(g["inputs"], v3) if not y]}
    if active == scoring.RULES_V3 and not use_v3:
        info["fallback"] = "部分公司缺逐人資料，本期仍採 v2"
    return main_, info["active"], info


def run(g: dict, cohort: str, run_date: dt.date, paths_data: Path, force=False, dry=False, active=None) -> dict:
    """cohort：月份「YYYY-MM」；上櫃（g['market']=='O'）期別自動加「-otc」，檔名與名單分開。"""
    market = g.get("market", "L")
    cohort = cohort_id(cohort[:7], market)
    n_picks = screen(market)["n_picks"]
    scored, rules, rinfo = score_all(g, active)
    res = select(scored, n=n_picks)
    funnel = funnel_stats(res, all_n=g["all_n"], deep_n=g["deep_n"])
    funnel.update({k: g[k2] for k, k2 in (("liquid", "liquid_n"), ("dd_used", "dd_used"), ("dd_steps", "dd_steps")) if k2 in g})
    prev = None
    prevs = sorted(p for p in (paths_data / "picks").glob("????-??*.json")
                   if market_of(p.stem) == market and p.stem < cohort and not p.stem.startswith("current"))
    if prevs:
        prev = json.loads(prevs[-1].read_text(encoding="utf-8"))
    doc, full = build_doc(cohort, run_date, g["base_date"], g["months"], g["window"], res, funnel, g["ctx"], prev, rules)
    full["rules"] = rinfo
    full["market"] = doc["market"] = market
    full["screen"] = doc["screen"] = screen(market)
    full["missing"] = g.get("missing", [])
    early_p = paths_data / "early" / f"{cohort}.json"
    if early_p.exists():
        e = json.loads(early_p.read_text(encoding="utf-8"))
        ec = {p["code"]: p["name"] for p in e["preview"]}
        fc = {p["code"]: p["name"] for p in doc["picks"]}
        full["early_diff"] = {"preview_only": [f"{k} {v}" for k, v in ec.items() if k not in fc],
                              "final_only": [f"{k} {v}" for k, v in fc.items() if k not in ec],
                              "reported": e["reported"], "deep": e["deep"]}
    shadow = None
    if rules == scoring.RULES_V3:
        shadow = shadow_v2_doc(g, cohort, run_date, prev, n_picks)
    if dry:
        return {"doc": doc, "full": full, "shadow": shadow}
    out = paths_data / "picks" / f"{cohort}.json"
    if out.exists() and not force:
        raise SystemExit(f"{out} 已發布，不覆寫（需要時加 --force）")
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    (paths_data / "picks" / current_name(market)).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    if shadow:
        sp = paths_data / "shadow" / f"{cohort}_v2.json"
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps(shadow, ensure_ascii=False, indent=1), encoding="utf-8")
    mdir = paths_data / "monthly"
    mdir.mkdir(parents=True, exist_ok=True)
    (mdir / f"{cohort}.json").write_text(json.dumps(full, ensure_ascii=False), encoding="utf-8")
    return {"doc": doc, "full": full, "shadow": shadow}


def shadow_v2_doc(g: dict, cohort: str, run_date: dt.date, prev: dict | None, n: int = 20) -> dict:
    """v3 為正式版時，另存 v2 前 n 名為對照名單（期別「<期別>-v2」），只用於每日追蹤與回測比較，不對外發布。"""
    res = select([scoring.score_v2(x) for x in g["inputs"]], n=n)
    f = funnel_stats(res, all_n=g["all_n"], deep_n=g["deep_n"])
    doc, _ = build_doc(cohort + "-v2", run_date, g["base_date"], g["months"], g["window"], res, f, g["ctx"], None,
                       scoring.RULES_VERSION)
    doc["shadow"] = True
    doc["market"] = g.get("market", "L")
    doc["note"] = "v2 對照名單：僅供回測比較，非正式選股"
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="月報選股")
    ap.add_argument("--date", help="執行日 YYYY-MM-DD（預設今天）")
    ap.add_argument("--cohort", help="期別 YYYY-MM（預設執行日所在月）")
    ap.add_argument("--raw-dir")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--prototype", help="改用原型手動資料夾（fund/hold/px2/tr）")
    ap.add_argument("--dry-run", action="store_true", help="只輸出結果摘要，不寫檔")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--data-dir", default=str(DATA))
    ap.add_argument("--rules", help="覆寫 config 的 active 版本（v2-2026-12-18／v3-person）")
    ap.add_argument("--market", default="all", choices=["L", "O", "all"], help="L＝上市、O＝上櫃、all＝兩者依序（預設）")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run_date = parse_date(a.date) if a.date else now_tw().date()
    cohort = a.cohort or run_date.strftime("%Y-%m")
    paths_data = Path(a.data_dir)
    if a.prototype:
        g = {"inputs": prototype_io.load(a.prototype), "all_n": 1078, "deep_n": 290, "base_date": "2026-12-17",
             "months": ["115/09", "115/10", "115/11"], "window": ["2026-10-16", "2026-12-17"],
             "ctx": {"months": ["9月", "10月", "11月"], "rev_month": "11 月", "start": "10/16", "eps_label": "前三季"}}
        out = run(g, cohort, run_date, paths_data, force=a.force, dry=a.dry_run, active=a.rules)
        _print(out)
        return 0
    rc = 0
    for m in (["L", "O"] if a.market == "all" else [a.market]):
        # 兩個市場各自執行；一邊失敗不影響另一邊
        if (paths_data / "picks" / f"{cohort_id(cohort, m)}.json").exists() and not (a.force or a.dry_run):
            print(f"== {MARKETS[m]['name']} {cohort_id(cohort, m)} 已發布，略過")
            continue
        try:
            c = Client(raw_dir=Path(a.raw_dir) if a.raw_dir else None, offline=a.offline,
                       save_dir=paths_data / "raw" / "monthly" / cohort_id(cohort, m))
            g = gather(run_date, c, paths_data, m)
            print(f"== {MARKETS[m]['name']}")
            _print(run(g, cohort, run_date, paths_data, force=a.force, dry=a.dry_run, active=a.rules))
        except (FetchError, SystemExit) as e:
            print(f"== {MARKETS[m]['name']} 失敗：{e}")
            rc = 1
    return rc


def _print(out: dict):
    for p in out["doc"]["picks"]:
        print(p["rank"], p["code"], p["name"], p["score"], p["pattern"], p["tier"])
    print(json.dumps(out["doc"]["funnel"], ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
