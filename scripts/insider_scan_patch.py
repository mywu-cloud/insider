"""研究用：補查掃描時「抓取失敗」的持股（只補指定的公司／月份），並重算明細旗標與 summary。
用法：PYTHONPATH=. python scripts/insider_scan_patch.py O 2026-06 3485 6465"""
from __future__ import annotations

import csv
import datetime as dt
import json
import sys
from pathlib import Path

from insider.http import Client
from insider.monthly import insider_month

OUT = Path("data/research/insider-scan-2026-12")
A, B = "內部人本人持股M0(張)", "內部人本人持股M1(張)"
FLAGS = {"dd18": "回落≥18%", "dd12": "回落≥12%", "dd8": "回落≥8%", "p30": "前30%", "union": "聯集"}


def main(market: str, period: str, codes: list[str]) -> None:
    p = OUT / f"detail_{market}.csv"
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        fields, rows = rd.fieldnames, list(rd)
    c = Client()
    for r in rows:
        if r["期別"] != period or r["代號"] not in codes:
            continue
        hs = []
        for col in ("M0月", "M1月"):
            y, m = map(int, r[col].split("-"))
            h = insider_month(c, r["代號"], dt.date(y, m, 1), None, Path("data"))
            if h is None:
                raise SystemExit(f"{r['代號']} {r[col]} 仍抓不到，未改動檔案")
            hs.append(h["self"])
        r[A], r[B] = round(hs[0]), round(hs[1])
        r["增減(張)"] = r[B] - r[A]
        r["內部人持股增加"] = "Y" if hs[1] > hs[0] else ""
        print("PATCH", r["代號"], r["名稱"], r[A], r[B], r["內部人持股增加"])
    S = [json.loads(x) for x in (OUT / "summary.jsonl").read_text(encoding="utf-8").splitlines()]
    for s in S:
        if s["market"] != market or s["run"][:7] != period:
            continue
        sel = [r for r in rows if r["期別"] == period]
        for k, col in FLAGS.items():
            s[k][1] = sum(1 for r in sel if r[col] == "Y" and r["內部人持股增加"] == "Y")
        s["step_used"] = next((t for t, k in ((-18, "dd18"), (-12, "dd12")) if s[k][1] >= s["need"]), -8)
        for r in sel:
            r["階梯式採用門檻"] = f"{-s['step_used']}%"
            r["階梯式候選"] = "Y" if r["內部人持股增加"] == "Y" and float(r["回落%"]) <= s["step_used"] else ""
        s["step_cand"] = sum(1 for r in sel if r["階梯式候選"] == "Y")
        s["fetch_fail"] = 0
        print("RESULT", json.dumps(s, ensure_ascii=False))
    with p.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fields)
        w.writeheader()
        w.writerows(rows)
    (OUT / "summary.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in S), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
