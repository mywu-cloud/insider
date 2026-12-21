"""上櫃（櫃買中心）解析器測試：tests/fixtures/tpex 為 2026-12-21 以 GitHub Actions 擷取的真實回應（裁切）。"""
import json
from pathlib import Path

from insider.sources import mops, openapi, tpex

FX = Path(__file__).parent / "fixtures/tpex"
J = lambda n: json.loads((FX / n).read_text(encoding="utf-8"))


def test_quotes():
    q = tpex.parse_quotes(J("otc_quotes_2026-12-18.json"))["prices"]
    w = q["3105"]   # 穩懋
    assert w["close"] == 586.0 and w["chg"] == 1.0 and w["high"] == 635.0 and w["vol_lots"] == 63548
    assert w["amt_wan"] == round(38566254000 / 1e4, 1) and w["issued"] == 423940384
    assert w["chg_pct"] == round(1 / 585 * 100, 2)
    assert tpex.parse_quotes({"stat": "ok", "tables": [{"data": []}]}) is None


def test_insti():
    i = tpex.parse_insti(J("otc_insti_2026-12-18.json"))
    assert i["3105"] == {"foreign_lots": 7580, "trust_lots": 1252}


def test_pe():
    p = tpex.parse_pe(J("otc_pe_2026-12-18.json"))
    assert p["3105"] == {"name": "穩懋", "pe": 55.6, "yield_pct": 0.34, "pb": 5.48}


def test_index_month():
    ix = tpex.parse_index_month(J("otc_index_2026-12.json"))
    assert ix["2026-12-01"]["close"] == 317.46 and ix["2026-12-01"]["chg"] == 14.37
    assert "2026-12-18" in ix


def test_exright_explicit_ratios():
    ev = {(e["code"], e["date"]): e for e in tpex.parse_exright_xr(J("otc_exright_2026-08_11.json"))}
    dz = ev[("6469", "2026-08-04")]   # 大樹：除權息，每仟股配 59.955 股
    assert dz["kind"] == "除權息" and abs(dz["stock_ratio"] - 0.059955) < 1e-6 and dz["sub_ratio"] == 0
    cs = ev[("6023", "2026-08-12")]   # 元大期：現增，每仟股認購 173.9 股
    assert cs["stock_ratio"] == 0 and abs(cs["sub_ratio"] - 0.173926) < 1e-6
    assert len(ev) == 47


def test_transfers_otc_17_columns():
    rows = mops.parse_t56sb12((FX / "t56sb12_OY_2026-12-18.html").read_text(encoding="utf-8"))
    assert len(rows) == 4
    r = {x["code"]: x for x in rows}["6762"]
    assert r["method"] == "盤後定價交易" and r["market_sale"] and r["shares_total"] == 550000


def test_openapi_otc_english_keys():
    b = openapi.parse_t187ap03(J("openapi_mopsfin_t187ap03_O.json"))
    assert b and all(v["shares"] and v["capital"] for v in b.values())
    e = openapi.parse_t187ap14(J("openapi_mopsfin_t187ap14_O.json"))
    assert all(v["eps"] is not None for v in e.values())
    h = openapi.parse_t187ap11(J("openapi_mopsfin_t187ap11_O.json"))
    assert h and all(x["held"] is not None for v in h.values() for x in v["rows"])
