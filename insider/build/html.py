"""產生 site/index.html（淺色背景、台股紅漲綠跌；樣式沿用 MY 認可的 2026-12-17 版面）。"""
from __future__ import annotations

import csv
import html
import json
from pathlib import Path

from ..markets import MARKETS, current_name, screen
from ..util import DATA, ROOT

TEMPLATE = Path(__file__).with_name("template.html")


def _read_csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def track_data(data: Path, cohort: str, cur: dict | None = None) -> dict | None:
    files = sorted(p for p in (data / "daily").glob("????-??-??.csv"))
    if not files:
        return None
    cur = cur or json.loads((data / "picks/current.json").read_text(encoding="utf-8"))
    b = cur["selected_on"]
    dates, avg, taiex, last_rows = [b[5:].replace("-", "/") + "（入選）"], [0.0], [0.0], []
    for p in files:
        rows = [r for r in _read_csv(p) if r["cohort"] == cohort]
        if not rows:
            continue
        cr = [float(r["cum_ret"]) for r in rows if r["cum_ret"] != ""]
        tx = next((float(r["taiex_cum_ret"]) for r in rows if r["taiex_cum_ret"] != ""), None)
        dates.append(p.stem[5:].replace("-", "/"))
        avg.append(sum(cr) / len(cr) if cr else None)
        taiex.append(tx)
        last_rows, last = rows, p.stem
    if not last_rows:
        return None
    for r in last_rows:
        r["note"] = html.escape(r.get("note") or "")
    return {"dates": dates, "avg": avg, "taiex": taiex, "rows": last_rows, "last": last}


SOURCES = {
    "L": "臺灣證券交易所（MI_INDEX 收盤行情、T86 三大法人、BWIBBU 本益比殖利率、TWT49U 除權息）；TWSE OpenAPI（t187ap11_L 董監持股、"
         "t187ap05_L 月營收、t187ap14_L EPS、t187ap03_L 公司基本資料）；公開資訊觀測站（stapap1 董監事持股餘額 __MONTHS__、上市公司持股轉讓日報表）。",
    "O": "證券櫃檯買賣中心（上櫃每日收盤行情、三大法人買賣明細、本益比殖利率、櫃買指數、除權除息計算結果表）；櫃買 OpenAPI（mopsfin_t187ap11_O "
         "董監持股、05_O 月營收、14_O EPS、03_O 公司基本資料）；公開資訊觀測站（stapap1 董監事持股餘額 __MONTHS__、上櫃公司持股轉讓日報表）。",
}
SCOPE = {"L": "僅上市股（上櫃另見上櫃頁）", "O": "僅上櫃股（上市另見上市頁；不含興櫃）"}


def liq_text(scr: dict) -> str:
    parts = []
    if scr.get("avg_amt_min_wan"):
        parts.append(f"日均成交金額 ≥{scr['avg_amt_min_wan']:,} 萬元")
    parts.append(f"日均量 ≥{scr['avg_vol_min_lots']:,} 張")
    return "、".join(parts)


def nav(market: str, available: list[str]) -> str:
    """上市／上櫃切換（相對連結：上市 site/、上櫃 site/otc/）。"""
    if len(available) < 2:
        return ""
    href = {"L": ("./" if market == "L" else "../"), "O": ("otc/" if market == "L" else "./")}
    return '<div class="mkt">' + "".join(
        f'<a href="{href[m]}" class="{"on" if m == market else ""}">{MARKETS[m]["name"]}</a>' for m in ("L", "O") if m in available) + "</div>"


def build(data: Path = DATA, out: Path | None = None, downloads: list | None = None, market: str = "L",
          available: list[str] | None = None) -> Path:
    cur = json.loads((data / "picks" / current_name(market)).read_text(encoding="utf-8"))
    cohort = cur["cohort"]
    full = json.loads((data / "monthly" / f"{cohort}.json").read_text(encoding="utf-8"))
    pool = full["pool"]
    picks = sorted([r for r in pool if r.get("picked")], key=lambda r: r["rank"])
    bt_p = data.parent / "reports" / ("backtest_summary.json" if market == "L" else "backtest_summary-otc.json")
    track = track_data(data, cohort, cur)
    scr = cur.get("screen") or screen(market)
    D = {"picks": picks, "pool": pool, "funnel": full["funnel"], "ctx": full["ctx"], "market": market,
         "bench": MARKETS[market]["bench"],
         "diff": {"new": full["diff"].get("new", []), "out": full["diff"].get("out", [])},
         "track": track, "downloads": downloads or [], "bt": json.loads(bt_p.read_text(encoding="utf-8")) if bt_p.exists() else None}
    m = cur["insider_months"]
    w0, w1 = cur["price_window"]
    sub = {
        "__BASE_DATE__": cur["selected_on"], "__COHORT__": cohort, "__RULES__": cur["rules_version"],
        "__MARKET__": MARKETS[market]["name"], "__N__": str(len(picks)), "__BENCH__": MARKETS[market]["bench"],
        "__LIQ__": liq_text(scr), "__SCOPE__": SCOPE[market],
        "__WIN__": f"{w0[5:].replace('-', '/')}→{w1[5:].replace('-', '/')}",
        "__WIN2__": f"{w0[5:].replace('-', '/')}–{w1[5:].replace('-', '/')}",
        "__M0__": full["ctx"]["months"][0], "__M1__": full["ctx"]["months"][2],
        "__CAND__": str(full["funnel"]["cand"]), "__PREV__": full["diff"].get("prev_cohort") or "無上一期",
        "__TRACK_DATE__": track["last"] if track else "（尚無資料）",
        "__EXCL__": "、".join(f"{e['name']}（{e['reason']}）" for e in cur.get("excluded", [])) or "無",
    }
    t = TEMPLATE.read_text(encoding="utf-8")
    t = t.replace("__SOURCES__", html.escape(SOURCES[market]))
    t = t.replace("__MONTHS__", html.escape(" → ".join(m)))
    t = t.replace("__NAV__", nav(market, available or [market]))
    from .method import method_html, sections
    t = t.replace("__METHOD__", method_html(cur, market))
    t = t.replace("__FLOW__", "<br>".join(html.escape(x) for x in sections(cur, market)[0][1]))
    for k, v in sub.items():
        t = t.replace(k, html.escape(v))
    t = t.replace("const D=__DATA__;", "const D=" + json.dumps(D, ensure_ascii=False).replace("</", "<\\/") + ";")
    out = out or ROOT / MARKETS[market]["site"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(t, encoding="utf-8")
    return out
