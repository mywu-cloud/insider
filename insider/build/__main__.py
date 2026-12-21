"""python -m insider.build → site/index.html 與 reports/台股跌深內部人加碼精選20檔_YYYY-MM.xlsx"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .. import DISCLAIMER
from ..markets import MARKETS, current_name, screen
from ..util import DATA, ROOT
from . import downloads, html as html_mod
from .xlsx import build_workbook


# Cloudflare Pages 以 repo 根目錄為輸出：首頁導向儀表板
ROOT_INDEX = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=site/"><title>台股跌深＋內部人加碼</title>
<script>location.replace('site/'+location.search+location.hash)</script></head>
<body style="font-family:sans-serif;background:#f6f7fb"><p>前往 <a href="site/">儀表板</a>…</p></body></html>
"""


def method_lines(cur: dict, full: dict, market: str = "L") -> list[str]:
    from .method import method_lines as _ml
    return _ml(cur, market)


def latest_track_rows(data: Path, cohort: str) -> list[dict]:
    files = sorted((data / "daily").glob("????-??-??.csv"))
    rows = []
    for p in files:
        with p.open(encoding="utf-8") as f:
            rows += [r for r in csv.DictReader(f) if r["cohort"] == cohort]
    return rows


def build_market(data: Path, out: Path, market: str, available: list[str]) -> tuple[Path, Path]:
    cur = json.loads((data / "picks" / current_name(market)).read_text(encoding="utf-8"))
    full = json.loads((data / "monthly" / f"{cur['cohort']}.json").read_text(encoding="utf-8"))
    pool = full["pool"]
    picks = sorted([r for r in pool if r.get("picked")], key=lambda r: r["rank"])
    ctx = full["ctx"]
    X = {"cohort": cur["cohort"], "base": cur["selected_on"], "rules": cur["rules_version"], "months": ctx["months"],
         "rev_month": ctx["rev_month"], "eps_label": ctx["eps_label"], "market": MARKETS[market]["name"],
         "n": len(picks), "liq": html_mod.liq_text(cur.get("screen") or screen(market)),
         "wk_labels": (ctx.get("wk_labels") or [""] * 10 + [""] * 10)[:10], "method": method_lines(cur, full, market)}
    wb = build_workbook(picks, pool, X, latest_track_rows(data, cur["cohort"]))
    name = (f"台股跌深內部人加碼精選{len(picks)}檔_{cur['cohort']}.xlsx" if market == "L"
            else f"台股跌深內部人加碼_上櫃精選{len(picks)}檔_{cur['cohort']}.xlsx")
    xp = out / "reports" / name
    xp.parent.mkdir(parents=True, exist_ok=True)
    wb.save(xp)
    site = out / MARKETS[market]["site"]
    dls = downloads.build(site, data, cur, full, xp)
    hp = html_mod.build(data, site / "index.html", dls, market, available)
    return hp, xp


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(DATA))
    ap.add_argument("--out-dir", default=str(ROOT))
    a = ap.parse_args(argv)
    data, out = Path(a.data_dir), Path(a.out_dir)
    available = [m for m in ("L", "O") if (data / "picks" / current_name(m)).exists()]
    for m in available:
        for p in build_market(data, out, m, available):
            print(p)
    (out / "index.html").write_text(ROOT_INDEX, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
