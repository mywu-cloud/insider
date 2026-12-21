"""2026-12 標準答案與正式名單的一致性（monthly.py 上線前的迴歸基準）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = json.loads((ROOT / "tests/fixtures/monthly_2026-12/expected.json").read_text(encoding="utf-8"))
PICKS = json.loads((ROOT / "data/picks/2026-12.json").read_text(encoding="utf-8"))


def test_pool_size_and_funnel():
    assert len(EXP["pool"]) == EXP["funnel"]["cand"] == PICKS["funnel"]["cand"] == 82
    assert PICKS["funnel"]["deep"] == 290 and PICKS["funnel"]["all"] == 1078


def test_picks_match_expected():
    exp = [r for r in EXP["pool"] if r["picked"]]
    exp.sort(key=lambda r: r["rank"])
    assert [r["code"] for r in exp] == [p["code"] for p in PICKS["picks"]]
    for r, p in zip(exp, PICKS["picks"]):
        assert r["score"] == p["score"] and r["h"] == p["insider_lots"] and r["d_lots"] == p["d_lots"]
        assert r["tier"] == p["tier"] and r["pattern"] == p["pattern"] and r["close"] == p["base_close"]


def test_score_is_components_minus_penalty():
    for r in EXP["pool"]:
        s = r["s"]
        assert round(s["ins"] + s["dd"] + s["fund"] + s["val"] + s["inst"] - r["pen_total"], 1) == r["score"], r["code"]


def test_excluded():
    assert {e["code"] for e in PICKS["excluded"]} == {"3532", "6830"}
