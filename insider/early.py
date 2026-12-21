"""10 日早鳥初篩（docs/05）：跌深池中「已申報上月持股」的公司先做 v2 簡易評分，產出預覽名單（未定案）。

  python -m insider.early --date 2027-01-10
輸出 data/early/YYYY-MM.json；16 日月報會自動列出預覽與正式名單的差異。
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from . import DISCLAIMER
from .analysis import scoring, texts
from .http import Client
from .markets import MARKETS, cohort_id, screen
from .monthly import funnel_stats, gather, score_all, select
from .util import DATA, now_tw, parse_date


def build_preview(g: dict, cohort: str, run_date: str) -> dict:
    market = g.get("market", "L")
    cohort = cohort_id(cohort[:7], market)
    scored, rules, _ = score_all(g)
    res = select(scored, n=screen(market)["n_picks"])
    f = funnel_stats(res, all_n=g["all_n"], deep_n=g["deep_n"])
    f.update({k: g[k2] for k, k2 in (("liquid", "liquid_n"), ("dd_used", "dd_used"), ("dd_steps", "dd_steps")) if k2 in g})
    return {
        "cohort": cohort, "market": market, "run_date": run_date, "status": "預覽（未定案，16 日正式月報為準）",
        "insider_months": g["months"], "price_window": g["window"], "rules_version": rules,
        "deep": g["deep_n"], "reported": g.get("reported_n"),
        "reported_ratio": round(g["reported_n"] / g["deep_n"], 3) if g.get("deep_n") else None,
        "funnel": f,
        "preview": [{"rank": r["rank"], "code": r["code"], "name": r["name"], "tier": r["tier"], "score": r["score"],
                     "pattern": r["pattern"], "close": r["close"], "d_lots": r["d_lots"], "eq_pct": round(r["eq_pct"], 3),
                     "core": texts.core(r), "notes": texts.auto_notes(r)} for r in res["picks"]],
        "excluded": [{"code": r["code"], "name": r["name"], "reason": r["excluded"]} for r in res["pool"] if r["excluded"]],
        "missing": g.get("missing", []), "generated_at": now_tw().isoformat(timespec="seconds"),
        "disclaimer": DISCLAIMER,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="10 日早鳥初篩")
    ap.add_argument("--date")
    ap.add_argument("--raw-dir")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--data-dir", default=str(DATA))
    ap.add_argument("--market", default="all", choices=["L", "O", "all"])
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run_date = parse_date(a.date) if a.date else now_tw().date()
    cohort = run_date.strftime("%Y-%m")
    data = Path(a.data_dir)
    rc = 0
    for m in (["L", "O"] if a.market == "all" else [a.market]):
        try:
            c = Client(raw_dir=Path(a.raw_dir) if a.raw_dir else None, offline=a.offline,
                       save_dir=data / "raw" / "early" / cohort_id(cohort, m))
            doc = build_preview(gather(run_date, c, data, m), cohort, run_date.isoformat())
        except Exception as e:   # 一個市場失敗不影響另一個
            print(f"== {MARKETS[m]['name']} 失敗：{e}")
            rc = 1
            continue
        out = data / "early" / f"{doc['cohort']}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"== {MARKETS[m]['name']}：已申報 {doc['reported']}／跌深池 {doc['deep']}；預覽 {len(doc['preview'])} 檔")
        for p in doc["preview"]:
            print(p["rank"], p["code"], p["name"], p["score"], p["pattern"])
    return rc


if __name__ == "__main__":
    sys.exit(main())
