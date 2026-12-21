# 共用：以原型輸入＋data/insider 真實逐人資料組成 monthly.run 的輸入 G
import datetime as dt
from pathlib import Path
from insider import monthly
from insider.analysis import prototype_io
_R = Path(__file__).resolve().parent.parent
_run = dt.date(2026, 12, 17)
_months = monthly.insider_months(_run)
_inputs = prototype_io.load(_R / "reference/prototype_2026-12-17")
G = {"inputs": _inputs, "person": {x["code"]: monthly.person_inputs(_R / "data", x["code"], _months, _run) for x in _inputs},
     "all_n": 1078, "deep_n": 290, "base_date": "2026-12-17", "months": ["115/09", "115/10", "115/11"],
     "window": ["2026-10-16", "2026-12-17"],
     "ctx": {"months": ["9月", "10月", "11月"], "rev_month": "11 月", "start": "10/16", "eps_label": "前三季", "wk_labels": []}}
