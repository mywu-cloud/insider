"""python -m insider.build → site/index.html 與 reports/台股跌深內部人加碼精選20檔_YYYY-MM.xlsx"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .. import DISCLAIMER
from ..util import DATA, ROOT
from . import downloads, html as html_mod
from .xlsx import build_workbook


# Cloudflare Pages 以 repo 根目錄為輸出：首頁導向儀表板
ROOT_INDEX = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=site/"><title>台股跌深＋內部人加碼</title>
<script>location.replace('site/'+location.search+location.hash)</script></head>
<body style="font-family:sans-serif;background:#f6f7fb"><p>前往 <a href="site/">儀表板</a>…</p></body></html>
"""


def method_lines(cur: dict, full: dict) -> list[str]:
    f, m, w = cur["funnel"], cur["insider_months"], cur["price_window"]
    excl = "、".join(f"{e['name']}（{e['reason']}）" for e in cur.get("excluded", [])) or "無"
    return [
        "篩選流程",
        f"A. 上市普通股 {f['all']:,} 檔中，股價區間（{w[0]}→{w[1]}）自高點回落 ≤−18% 且日均量 ≥1,000 張：{f['deep']} 檔",
        f"B. 公開資訊觀測站 董監事、經理人、10% 以上大股東「本人」持股合計，{m[2]} 較 {m[0]} 增加：{f['cand']} 檔；再查 {m[1]} 判斷連續性",
        f"C. 綜合評分（詳見「評分明細」）；剔除：{excl}；取前 {f['picked']} 檔",
        "", "持股變化判讀", "連續加碼：兩段皆增加；單月加碼：只有一段增加；增減互見：一增一減",
        f"設質變化：董監設質比例 {m[2]} − {m[0]}；上升代表可能以股票質押融資，需警覺資金壓力",
        f"申報轉讓：{w[0]}–{w[1]} 公開資訊觀測站「上市公司持股轉讓日報表」，分為市場賣出（一般交易、盤後定價、鉅額）與非市場移轉（洽特定人、贈與、信託）",
        "", "扣分", "質押>30% −5；設質比例上升 ≥5 個百分點 −5；市場賣出申報 ≥ 淨增持 50% 或 ≥ 股本 0.5% −8、未達門檻 −3；EPS≤0 −10；增持<30 張 −8（S6、S7 <10 張）",
        "", "資料來源", "臺灣證券交易所：MI_INDEX 每日收盤行情、T86 三大法人、BWIBBU 本益比殖利率淨值比",
        "TWSE OpenAPI：t187ap11_L 董監持股、t187ap05_L 月營收、t187ap14_L 每股盈餘、t187ap03_L 公司基本資料",
        f"公開資訊觀測站：stapap1 董事監察人持股餘額（{'、'.join(m)}）、t56sb12 上市公司持股轉讓日報表",
        "", "限制", "僅上市股；內部人增加可能來自現增／私募認購、配股、董事改選或法人代表異動；申報轉讓為「預定」，不代表已成交；董監持股率可能因法人多席重複揭露而偏高",
        "", "免責聲明", DISCLAIMER,
    ]


def latest_track_rows(data: Path, cohort: str) -> list[dict]:
    files = sorted((data / "daily").glob("????-??-??.csv"))
    rows = []
    for p in files:
        with p.open(encoding="utf-8") as f:
            rows += [r for r in csv.DictReader(f) if r["cohort"] == cohort]
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(DATA))
    ap.add_argument("--out-dir", default=str(ROOT))
    a = ap.parse_args(argv)
    data, out = Path(a.data_dir), Path(a.out_dir)
    cur = json.loads((data / "picks/current.json").read_text(encoding="utf-8"))
    full = json.loads((data / "monthly" / f"{cur['cohort']}.json").read_text(encoding="utf-8"))
    pool = full["pool"]
    picks = sorted([r for r in pool if r.get("picked")], key=lambda r: r["rank"])
    ctx = full["ctx"]
    X = {"cohort": cur["cohort"], "base": cur["selected_on"], "rules": cur["rules_version"], "months": ctx["months"],
         "rev_month": ctx["rev_month"], "eps_label": ctx["eps_label"],
         "wk_labels": (ctx.get("wk_labels") or [""] * 10 + [""] * 10)[:10], "method": method_lines(cur, full)}
    wb = build_workbook(picks, pool, X, latest_track_rows(data, cur["cohort"]))
    xp = out / "reports" / f"台股跌深內部人加碼精選20檔_{cur['cohort']}.xlsx"
    xp.parent.mkdir(parents=True, exist_ok=True)
    wb.save(xp)
    dls = downloads.build(out / "site", data, cur, full, xp)
    hp = html_mod.build(data, out / "site/index.html", dls)
    (out / "index.html").write_text(ROOT_INDEX, encoding="utf-8")
    print(hp)
    print(xp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
