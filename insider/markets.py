"""市場定義：上市（L）與上櫃（O）分開篩選、分開名單、分開追蹤與回測（MY 2026-12-21 決定）。"""
from __future__ import annotations

from functools import lru_cache

import yaml

from .util import ROOT

MARKETS = {
    "L": {"id": "L", "name": "上市", "suffix": "", "report": "SY", "bench": "加權指數", "site": "site"},
    "O": {"id": "O", "name": "上櫃", "suffix": "-otc", "report": "OY", "bench": "櫃買指數", "site": "site/otc"},
}


def cohort_id(month: str, market: str) -> str:
    """'2027-01' + 'O' → '2027-01-otc'。"""
    return month + MARKETS[market]["suffix"]


def market_of(cohort: str) -> str:
    return "O" if "-otc" in cohort else "L"


def current_name(market: str) -> str:
    return "current.json" if market == "L" else "current-otc.json"


@lru_cache(maxsize=1)
def _cfg() -> dict:
    return yaml.safe_load(open(ROOT / "config/scoring.yaml", encoding="utf-8"))


def screen(market: str) -> dict:
    """篩選條件：drawdown_max、avg_vol_min_lots、avg_amt_min_wan（萬元，可無）、n_picks。"""
    c = _cfg()
    s = dict(c["screen"] if market == "L" else c["screen_otc"])
    s.setdefault("n_picks", 20)
    return s
