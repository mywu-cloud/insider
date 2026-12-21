"""讀取 2026-12 原型的手動資料格式（fund.txt／hold.txt／px2.txt／tr.json）。

用途：迴歸測試，以及備援方案 B（資料由瀏覽器抓好後以同格式提供）。
"""
from __future__ import annotations

import json
import math
from pathlib import Path


def _f(x):
    try:
        v = float(x)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def load(dirpath: str | Path) -> list[dict]:
    d = Path(dirpath)
    fund = {}
    for it in (d / "fund.txt").read_text(encoding="utf-8").strip().split(";"):
        p = it.split(",")
        fund[p[0]] = dict(ind=p[1].replace("電腦及週邊設", "電腦及週邊設備").replace("設備備", "設備"),
                          yoy=_f(p[2]), cum=_f(p[3]), eps=_f(p[4]), opm=_f(p[5]), sh=int(p[6]))
    hold = {}
    for it in (d / "hold.txt").read_text(encoding="utf-8").replace("\n", ";").strip(";").split(";"):
        p = it.split(",")
        hold[p[0]] = [tuple(int(x) for x in s.split(":")) for s in p[1:]]
    tr = json.loads((d / "tr.json").read_text(encoding="utf-8"))
    rows = []
    for line in (d / "px2.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        p = line.strip().split("|")
        c = p[0]
        r = dict(code=c, name=p[1], close=_f(p[2]), ch2m=_f(p[3]), dd=_f(p[4]), vol=int(p[5]), f2m=int(p[6]),
                 i2m=int(p[7]), f10=int(p[8]), i10=int(p[9]), yld=_f(p[10]), pe=_f(p[11]), pb=_f(p[12]),
                 wk=[_f(x) for x in p[13].split("/")])
        r.update(fund[c])
        r["hold"] = hold[c]
        r["tr"] = tr.get(c, {"m": 0, "nm": 0, "det": ""})
        rows.append(r)
    return rows
