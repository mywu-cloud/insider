"""董監逐人持股回補（逐人分析 v3 需要 M−3～M1 與過去 12 個月歷史）。

  python -m insider.backfill --cohort 2026-12 --months 12          # 該期候選池全部公司，往前 12 個月
  python -m insider.backfill --codes 2890,2465 --from 115/01 --to 115/11
已存在的 data/insider/YYYY-MM/CODE.json 不重抓。觀測站只能單執行緒（節流與 WAF 暫停由 Client 處理）。
另抓區間內除權除息（TWT49U）存 data/events/twt49u_*.json，供配股（XR）判斷。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import sys
from pathlib import Path

from .analysis import holdings
from .http import Client, FetchError
from .monthly import insider_months, month_add
from .sources import mops, twse
from .util import DATA, now_tw, roc_year

log = logging.getLogger("insider.backfill")


def parse_roc_ym(s: str) -> dt.date:
    y, m = s.split("/")
    return dt.date(int(y) + 1911, int(m), 1)


def fetch_month(c: Client, data: Path, code: str, ym: dt.date) -> str:
    p = data / "insider" / ym.strftime("%Y-%m") / f"{code}.json"
    if p.exists():
        return "cached"
    try:
        j = mops.fetch_stapap1(c, code, roc_year(ym), ym.month)
    except FetchError as e:
        log.warning("%s %s 失敗：%s", code, ym, e)
        return "error"
    rows = mops.parse_stapap1(j)
    if not rows:
        return "empty"
    p.parent.mkdir(parents=True, exist_ok=True)
    total = mops.parse_stapap1_total(j)
    p.write_text(json.dumps({"code": code, "ym": f"{roc_year(ym)}/{ym.month:02d}",
                             "fetched_at": now_tw().isoformat(timespec="seconds"),
                             "total_all_dir_sup": total["allDirectorSupervisor"][0] if total else None,
                             "rows": holdings.person_rows(rows)}, ensure_ascii=False), encoding="utf-8")
    return "ok"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", help="取 data/monthly/YYYY-MM.json 候選池的全部代號")
    ap.add_argument("--codes", help="逗號分隔代號")
    ap.add_argument("--months", type=int, default=12, help="以 cohort 的 M1 為終點往前幾個月")
    ap.add_argument("--from", dest="ym_from", help="起始民國年月 115/01")
    ap.add_argument("--to", dest="ym_to", help="結束民國年月 115/11")
    ap.add_argument("--data-dir", default=str(DATA))
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    data = Path(a.data_dir)
    codes: list[str] = []
    end = None
    if a.cohort:
        full = json.loads((data / "monthly" / f"{a.cohort}.json").read_text(encoding="utf-8"))
        codes += [r["code"] for r in full["pool"]]
        y, m = map(int, a.cohort.split("-"))
        end = insider_months(dt.date(y, m, 16))[2]
    if a.codes:
        codes += [x.strip() for x in a.codes.split(",") if x.strip()]
    codes = sorted(set(codes))
    if a.ym_to:
        end = parse_roc_ym(a.ym_to)
    start = parse_roc_ym(a.ym_from) if a.ym_from else month_add(end, -(a.months - 1))
    months = []
    d = start
    while d <= end:
        months.append(d)
        d = month_add(d, 1)
    log.info("%d 家 × %d 個月（%s～%s）", len(codes), len(months), months[0], months[-1])
    c = Client()
    stat: dict[str, int] = {}
    for code in codes:
        for ym in months:
            r = fetch_month(c, data, code, ym)
            stat[r] = stat.get(r, 0) + 1
    # 除權除息（配股率），涵蓋整段月份
    ev = data / "events"
    ev.mkdir(parents=True, exist_ok=True)
    s, e = months[0], month_add(months[-1], 1) - dt.timedelta(days=1)
    try:
        j = twse.fetch_twt49u(c, s, e)
        (ev / f"twt49u_{s:%Y%m}_{e:%Y%m}.json").write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
        stat["twt49u_rows"] = len(j.get("data") or [])
    except FetchError as ex:
        log.warning("TWT49U 失敗：%s", ex)
    print(json.dumps(stat, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
