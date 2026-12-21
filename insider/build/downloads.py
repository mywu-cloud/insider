"""網站下載檔（site/downloads/）：CSV（UTF-8 BOM，Excel 直接開不亂碼）與 Excel 月報。

檔名用英數字（網址穩定），下載時以 <a download> 提供中文檔名。
"""
from __future__ import annotations

import csv
import shutil
from pathlib import Path

from .. import DISCLAIMER


def _write(p: Path, header: list[str], rows: list[list]):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
        w.writerow([])
        w.writerow([f"免責聲明：{DISCLAIMER}"])


def _p(v, scale=1, nd=2):
    return "" if v is None else round(v * scale, nd)


def build(site: Path, data: Path, cur: dict, full: dict, xlsx_path: Path) -> list[dict]:
    d = site / "downloads"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    c = cur["cohort"]
    M = full["ctx"]["months"]
    pool = sorted(full["pool"], key=lambda r: -r["score"])
    picks = sorted([r for r in pool if r.get("picked")], key=lambda r: r["rank"])
    out = []

    head = ["排名", "代號", "名稱", "族群題材", "級距", "綜合分", "型態", "入選收盤", "自高點回落%", "區間漲跌%", "增持(張)",
            "增持占股本%", "等效增持%", "董監持股率%", f"{M[0]}持股(張)", f"{M[1]}持股(張)", f"{M[2]}持股(張)",
            f"設質%{M[0]}", f"設質%{M[2]}", "市場賣出申報(張)", "非市場移轉(張)", "累計營收YoY%", "當月營收YoY%", "EPS",
            "營益率%", "本益比", "PB", "殖利率%", "外資10日(張)", "投信10日(張)", "外資區間(張)", "投信區間(張)", "扣分", "核心買點", "風險提醒"]
    rows = [[r["rank"], r["code"], r["name"], r.get("theme", ""), r["tier"], r["score"], r["pattern"], r["close"], r["dd"],
             r["ch2m"], r["d_lots"], _p(r["d_pct_sh"], 1, 3), _p(r["eq_pct"]), "重複揭露>100%" if r["dir_pct"] > 100 else _p(r["dir_pct"], 1, 1),
             *r["h"], r["plr"][0], r["plr"][2], r["tr_m"], r["tr_nm"], _p(r["cum"], 1, 1), _p(r["yoy"], 1, 1),
             _p(r["eps"]), _p(r["opm"], 1, 1), _p(r["pe"], 1, 1), _p(r["pb"]), _p(r["yld"]), r["f10"], r["i10"], r["f2m"], r["i2m"],
             r["pen_total"], r.get("core", ""), r.get("note", "")] for r in picks]
    _write(d / f"picks_{c}.csv", head, rows)
    out.append({"href": f"downloads/picks_{c}.csv", "name": f"精選{len(picks)}檔_{c}.csv", "label": f"精選 {len(picks)} 檔", "fmt": "CSV"})

    head = ["代號", "名稱", "產業", "級距", "評分", "入選", "剔除原因", "型態", "自高點回落%", "區間漲跌%", "增持(張)", "等效增持%",
            f"{M[0]}持股(張)", f"{M[1]}持股(張)", f"{M[2]}持股(張)", f"設質%{M[0]}", f"設質%{M[1]}", f"設質%{M[2]}",
            "市場賣出申報(張)", "非市場移轉(張)", "申報轉讓明細", "累計營收YoY%", "EPS", "本益比", "PB", "殖利率%",
            "外資10日", "投信10日", "外資區間", "投信區間", "日均量(張)"]
    rows = [[r["code"], r["name"], r.get("ind", ""), r["tier"], r["score"], "★" if r.get("picked") else "", r.get("excluded", ""),
             r["pattern"], r["dd"], r["ch2m"], r["d_lots"], _p(r["eq_pct"]), *r["h"], *r["plr"], r["tr_m"], r["tr_nm"], r["tr_det"],
             _p(r["cum"], 1, 1), _p(r["eps"]), _p(r["pe"], 1, 1), _p(r["pb"]), _p(r["yld"]), r["f10"], r["i10"], r["f2m"], r["i2m"], r["vol"]]
            for r in pool]
    _write(d / f"pool_{c}.csv", head, rows)
    out.append({"href": f"downloads/pool_{c}.csv", "name": f"候選池{len(pool)}檔_{c}.csv", "label": f"候選池 {len(pool)} 檔", "fmt": "CSV"})

    from ..daily import DAILY_FIELDS
    from ..markets import market_of
    mk = market_of(c)
    files = sorted((data / "daily").glob("????-??-??.csv"))
    rows, ndays = [], 0
    for p in files:
        with p.open(encoding="utf-8") as f:
            got = [r for r in csv.DictReader(f) if market_of(r["cohort"]) == mk]
        if got:
            ndays += 1
            rows += [[r.get(k, "") for k in DAILY_FIELDS] for r in got]
    if rows:
        zh = {"date": "日期", "code": "代號", "name": "名稱", "cohort": "期別", "market": "市場", "bench": "比較基準",
              "open": "開盤", "high": "最高", "low": "最低",
              "close": "收盤", "chg": "漲跌", "chg_pct": "漲跌幅%", "vol_lots": "成交量(張)", "foreign_lots": "外資(張)",
              "trust_lots": "投信(張)", "base_close": "入選價", "base_date": "入選日", "cum_ret": "累積報酬",
              "taiex_cum_ret": "大盤同期報酬", "excess_ret": "超額報酬", "day_n": "入選後第幾日", "max_ret": "最大漲幅",
              "min_ret": "最大跌幅", "stop_flag": "停損旗標", "insider_sell_flag": "內部人申報賣出", "note": "說明"}
        _write(d / "daily_tracking.csv", [zh.get(k, k) for k in DAILY_FIELDS], rows)
        out.append({"href": "downloads/daily_tracking.csv", "name": f"每日追蹤_{'上櫃' if mk == 'O' else '上市'}.csv",
                    "label": f"每日追蹤（{ndays} 個交易日）", "fmt": "CSV"})

    tp = data / "backtest/trades.csv"
    if tp.exists():
        with tp.open(encoding="utf-8") as f:
            rd = list(csv.reader(f))
        body = [r for r in rd[1:] if r and market_of(r[0]) == mk]
        if body:
            _write(d / "backtest_trades.csv", rd[0], body)
            out.append({"href": "downloads/backtest_trades.csv", "name": f"回測交易紀錄_{'上櫃' if mk == 'O' else '上市'}.csv",
                        "label": "回測交易紀錄", "fmt": "CSV"})

    if xlsx_path.exists():
        shutil.copy(xlsx_path, d / f"insider_{c}.xlsx")
        out.insert(0, {"href": f"downloads/insider_{c}.xlsx", "name": xlsx_path.name, "label": "完整月報（含公式、每日追蹤）", "fmt": "Excel"})
    return out
