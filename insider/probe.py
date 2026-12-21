"""端點探測：對 docs/02 的每個端點各打一次，輸出狀態與筆數。

用途：驗證 GitHub Actions（境外 IP）是否被證交所／觀測站擋（docs/08）。
  python -m insider.probe --date 2026-12-18
結果寫到 logs/probe-<時間>.json；若在 Actions 中執行，同時寫入 job summary。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time

from .http import Client, FetchError, WAF_MARK
from .sources import mops, openapi, twse
from .util import ROOT, now_tw, parse_date, roc_year


def _count(obj) -> int | None:
    if isinstance(obj, list):
        return len(obj)
    if isinstance(obj, dict):
        for k in ("prices", "data"):
            if k in obj:
                return len(obj[k])
        return len(obj)
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="測試用交易日 YYYY-MM-DD，預設上一個平日")
    a = ap.parse_args(argv)
    d = parse_date(a.date) if a.date else now_tw().date() - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    m = d.replace(day=1) - dt.timedelta(days=1)  # 上個月（董監持股月報）

    c = Client(retries=1)
    tests = [
        ("A1 MI_INDEX", lambda: twse.parse_mi_index(twse.fetch_mi_index(c, d))),
        ("A2 T86", lambda: twse.parse_t86(twse.fetch_t86(c, d))),
        ("A3 BWIBBU_d", lambda: twse.parse_bwibbu(twse.fetch_bwibbu(c, d))),
        ("A4 TWT49U", lambda: twse.parse_twt49u(twse.fetch_twt49u(c, d - dt.timedelta(days=30), d))),
        *[(f"B {n}", (lambda n=n: openapi.fetch(c, n))) for n in openapi.ENDPOINTS],
        ("C1 stapap1 2330", lambda: mops.parse_stapap1(mops.fetch_stapap1(c, "2330", roc_year(m), m.month))),
        ("C2 t56sb12", lambda: mops.parse_t56sb12(mops.fetch_t56sb12(c, d))),
    ]
    results = []
    for name, fn in tests:
        t0 = time.monotonic()
        try:
            out = fn()
            n = _count(out)
            res = {"endpoint": name, "ok": out is not None and n != 0, "rows": n, "sec": round(time.monotonic() - t0, 2)}
            if name.startswith("B ") and isinstance(out, list) and out:
                res["keys"] = list(out[0].keys())      # 實測欄位名稱，用來校正 openapi 解析器
                res["sample"] = out[:2]
            results.append(res)
        except FetchError as e:
            results.append({"endpoint": name, "ok": False, "error": str(e)[:300], "waf": WAF_MARK in str(e) or "WAF" in str(e),
                            "sec": round(time.monotonic() - t0, 2)})
        except Exception as e:  # 解析錯誤也要回報，不中斷
            results.append({"endpoint": name, "ok": False, "error": f"{type(e).__name__}: {e}"[:300],
                            "sec": round(time.monotonic() - t0, 2)})
        print(json.dumps(results[-1], ensure_ascii=False))

    rep = {"at": now_tw().isoformat(timespec="seconds"), "date": d.isoformat(),
           "runner": os.environ.get("RUNNER_NAME", "local"), "results": results}
    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    (logs / f"probe-{now_tw():%Y%m%d-%H%M}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a", encoding="utf-8") as f:
            f.write(f"## 端點探測（{d}，runner：{rep['runner']}）\n\n| 端點 | 結果 | 筆數 | 秒 | 錯誤 |\n|---|---|---|---|---|\n")
            for r in results:
                f.write(f"| {r['endpoint']} | {'✅' if r['ok'] else '❌'} | {r.get('rows', '')} | {r['sec']} | {r.get('error', '')} |\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
