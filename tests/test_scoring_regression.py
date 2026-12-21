"""v2 評分迴歸測試：以原型輸入重算，必須與 2026-12-17 月報（MY 認可）逐項一致。"""
import json
from pathlib import Path

import pytest

from insider import monthly
from insider.analysis import prototype_io, scoring, texts

ROOT = Path(__file__).resolve().parent.parent
EXP = json.loads((ROOT / "tests/fixtures/monthly_2026-12/expected.json").read_text(encoding="utf-8"))
EXP_POOL = {r["code"]: r for r in EXP["pool"]}
INPUTS = prototype_io.load(ROOT / "reference/prototype_2026-12-17")
CTX = {"months": ["9月", "10月", "11月"], "rev_month": "11 月", "start": "10/16", "eps_label": "前三季"}
FIELDS = ["h", "plr", "dir_lots", "cap_yi", "tier", "base", "rng", "d_lots", "pattern", "lvtxt", "tr_m", "tr_nm",
          "sell_flag", "s", "pen", "pen_total", "score"]
FLOATS = ["d_pct_sh", "d_pct_hold", "eq_pct", "dir_pct", "self_pct"]


@pytest.mark.parametrize("inp", INPUTS, ids=lambda r: r["code"])
def test_each_company_matches(inp):
    r = scoring.score_v2(inp)
    e = EXP_POOL[inp["code"]]
    for k in FIELDS:
        assert r[k] == e[k], (inp["code"], k, r[k], e[k])
    for k in FLOATS:
        assert abs(r[k] - e[k]) < 1e-9, (inp["code"], k)


def test_selection_and_texts_match():
    res = monthly.select([scoring.score_v2(x) for x in INPUTS], n=20)
    picks = res["picks"]
    exp = sorted([r for r in EXP["pool"] if r["picked"]], key=lambda r: r["rank"])
    assert [p["code"] for p in picks] == [e["code"] for e in exp]
    for p, e in zip(picks, exp):
        assert texts.reasons(p, CTX) == e["reasons"], p["code"]
        assert texts.core(p) == e["core"], p["code"]
    ours = {r["code"]: r["excluded"] for r in res["pool"] if r["excluded"]}
    exp_ex = {r["code"]: r["excluded"] for r in EXP["pool"] if r["excluded"]}
    assert exp_ex.items() <= ours.items()
    # docs/03 的自動規則另外標出 6116（營益率負、EPS 正）、6873（PE 224）；原型當時未標，但兩檔都在入選線之外
    assert set(ours) - set(exp_ex) == {"6116", "6873"}
    cutoff = picks[-1]["score"]
    assert all(EXP_POOL[c]["score"] < cutoff for c in set(ours) - set(exp_ex))


def test_funnel_counts():
    res = monthly.select([scoring.score_v2(x) for x in INPUTS], n=20)
    f = monthly.funnel_stats(res, all_n=1078, deep_n=290)
    for k in ("cand", "picked", "pattern", "pick_pattern", "tiers", "pl_up", "sell"):
        assert f[k] == EXP["funnel"][k], k
