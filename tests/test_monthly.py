"""月報流程的單元測試（行情特徵、轉讓彙總、蒐集流程串接）。"""
import csv
import datetime as dt
from pathlib import Path

from insider import monthly

FX = Path(__file__).parent / "fixtures"


def test_months_and_window():
    run = dt.date(2027, 1, 16)
    assert [m.isoformat() for m in monthly.insider_months(run)] == ["2026-10-01", "2026-11-01", "2026-12-01"]
    assert monthly.window_start(run) == dt.date(2026, 11, 16)
    assert monthly.roc_ym(dt.date(2026, 12, 1)) == "115/12"


def _day(close, high, vol=2000):
    return {"close": close, "high": high, "vol_lots": vol, "name": "甲"}


def test_price_features():
    days = [(dt.date(2026, 12, d), {"prices": {"1111": _day(c, h)}}) for d, c, h in
            [(1, 100, 101), (2, 110, 120), (3, 90, 95), (4, 80, 85)]]
    t86 = {dt.date(2026, 12, 4): {"1111": {"foreign_lots": 5, "trust_lots": -2}}}
    f = monthly.price_features(days, t86)["1111"]
    assert f["close"] == 80 and f["ch2m"] == -20.0 and f["dd"] == round((80 / 120 - 1) * 100, 1)
    assert f["vol"] == 2000 and f["f10"] == 5 and f["i10"] == -2


def test_transfer_summary_real_day():
    with open(FX.parent.parent / "data/transfers/2026-12-18.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["market_sale"] = r["market_sale"] == "true"
        r["shares_total"] = int(r["shares_total"])
    s = monthly.transfer_summary(rows)
    assert s["2535"]["m"] == 3050 + 12058 and s["2535"]["nm"] == 0
    assert s["1711"] == {"m": 0, "nm": 50, "chair_m": 0, "det": "12/18 董事本人 贈與 50 張"}


def test_gather_pipeline_with_stubbed_sources(monkeypatch, tmp_path):
    """以假資料驗證流程串接（不代表真實行情）：只有跌深且 self 增加者進候選池。"""
    from insider.sources import mops, openapi, twse
    days = {dt.date(2026, 12, d): d for d in (1, 2, 3, 4)}
    px = {"1111": [100, 100, 80, 70], "2222": [100, 100, 99, 98], "3333": [100, 90, 80, 70]}
    monkeypatch.setattr(twse, "fetch_mi_index", lambda c, d: d)
    monkeypatch.setattr(twse, "parse_mi_index", lambda d: None if d not in days else {"prices": {
        k: {"close": v[days[d] - 1], "high": v[days[d] - 1], "vol_lots": 3000, "amt_wan": 5000, "name": k} for k, v in px.items()},
        "taiex": None, "n_rows": 3})
    monkeypatch.setattr(twse, "fetch_t86", lambda c, d: d)
    monkeypatch.setattr(twse, "parse_t86", lambda d: {})
    monkeypatch.setattr(twse, "fetch_bwibbu", lambda c, d: d)
    monkeypatch.setattr(twse, "parse_bwibbu", lambda d: {"1111": {"pe": 10, "pb": 1, "yield_pct": 3}})
    rows = lambda held: [{"title": "董事長本人", "name": "某", "held": held, "pledged": 0}]
    hist = {("1111", 9): 1_000_000, ("1111", 10): 1_200_000, ("1111", 11): 1_500_000,
            ("3333", 9): 1_000_000, ("3333", 10): 900_000, ("3333", 11): 900_000}
    monkeypatch.setattr(openapi, "fetch", lambda c, n, tag: n)
    monkeypatch.setattr(openapi, "parse_t187ap11", lambda x: {})
    monkeypatch.setattr(openapi, "parse_t187ap03", lambda x: {k: {"shares": 50_000_000, "capital": 500_000_000} for k in px})
    monkeypatch.setattr(openapi, "parse_t187ap05", lambda x: {"1111": {"ym": "11511", "yoy": 10.0, "cum_yoy": 5.0, "industry": "測試"}})
    monkeypatch.setattr(openapi, "parse_t187ap14", lambda x: {"1111": {"year": "115", "q": "3", "eps": 1.0, "rev": 100, "op": 10}})
    monkeypatch.setattr(mops, "fetch_stapap1", lambda c, code, y, m: (code, m))
    monkeypatch.setattr(mops, "parse_stapap1", lambda k: rows(hist[k]) if k in hist else [])
    monkeypatch.setattr(mops, "fetch_t56sb12", lambda c, d, report="SY": "")
    monkeypatch.setattr(twse, "fetch_twt49u", lambda c, s, e: {"stat": "OK", "fields": [], "data": []})
    monkeypatch.setattr(monthly, "window_start", lambda run: dt.date(2026, 12, 1))
    g = monthly.gather(dt.date(2026, 12, 16), None, tmp_path)
    assert g["deep_n"] == 2 and [x["code"] for x in g["inputs"]] == ["1111"]  # 3333 self 減少；2222 未跌深
    x = g["inputs"][0]
    assert x["hold"] == [(1000, 0, 1000), (1200, 0, 1200), (1500, 0, 1500)] and x["opm"] == 10.0 and x["cap_yi"] == 5.0
    assert g["months"] == ["115/09", "115/10", "115/11"] and g["ctx"]["rev_month"] == "11 月"
    assert (tmp_path / "insider/2026-11/1111.json").exists()
    out = monthly.run(g, "2026-12", dt.date(2026, 12, 16), tmp_path, dry=True)
    assert out["doc"]["picks"][0]["code"] == "1111" and out["doc"]["disclaimer"]


def _stub(monkeypatch, px, hist):
    from insider.sources import mops, openapi, twse
    days = {dt.date(2026, 12, d): d for d in (1, 2, 3, 4)}
    monkeypatch.setattr(twse, "fetch_mi_index", lambda c, d: d)
    monkeypatch.setattr(twse, "parse_mi_index", lambda d: None if d not in days else {"prices": {
        k: {"close": v[days[d] - 1], "high": v[days[d] - 1], "vol_lots": 3000, "amt_wan": 5000, "name": k} for k, v in px.items()},
        "taiex": None, "n_rows": 3})
    monkeypatch.setattr(twse, "fetch_t86", lambda c, d: d)
    monkeypatch.setattr(twse, "parse_t86", lambda d: {})
    monkeypatch.setattr(twse, "fetch_bwibbu", lambda c, d: d)
    monkeypatch.setattr(twse, "parse_bwibbu", lambda d: {"1111": {"pe": 10, "pb": 1, "yield_pct": 3}})
    rows = lambda held: [{"title": "董事長本人", "name": "某", "held": held, "pledged": 0}]
    monkeypatch.setattr(openapi, "fetch", lambda c, n, tag: n)
    monkeypatch.setattr(openapi, "parse_t187ap11", lambda x: {})
    monkeypatch.setattr(openapi, "parse_t187ap03", lambda x: {k: {"shares": 50_000_000, "capital": 500_000_000} for k in px})
    monkeypatch.setattr(openapi, "parse_t187ap05", lambda x: {"1111": {"ym": "11511", "yoy": 10.0, "cum_yoy": 5.0, "industry": "測試"}})
    monkeypatch.setattr(openapi, "parse_t187ap14", lambda x: {"1111": {"year": "115", "q": "3", "eps": 1.0, "rev": 100, "op": 10}})
    monkeypatch.setattr(mops, "fetch_stapap1", lambda c, code, y, m: (code, m))
    monkeypatch.setattr(mops, "parse_stapap1", lambda k: rows(hist[k]) if k in hist else [])
    monkeypatch.setattr(mops, "fetch_t56sb12", lambda c, d, report="SY": "")
    monkeypatch.setattr(twse, "fetch_twt49u", lambda c, s, e: {"stat": "OK", "fields": [], "data": []})
    monkeypatch.setattr(monthly, "window_start", lambda run: dt.date(2026, 12, 1))


def test_stepped_drawdown_loosens_until_enough_candidates(monkeypatch, tmp_path):
    """階梯式放寬：−18% 候選不足 n_picks×1.5 時放寬到 −12%、−8%；足夠就停在第一階。dd_pct 給 v3 跌深計分。"""
    px = {"1111": [100, 100, 80, 70], "2222": [100, 100, 95, 90], "3333": [100, 99, 98, 98]}
    hist = {("1111", 9): 1_000_000, ("1111", 10): 1_100_000, ("1111", 11): 1_200_000,
            ("2222", 9): 1_000_000, ("2222", 10): 1_100_000, ("2222", 11): 1_200_000}
    _stub(monkeypatch, px, hist)
    base = monthly.screen("L")
    monkeypatch.setattr(monthly, "screen", lambda m: dict(base, n_picks=2, min_cand_ratio=1.0))
    g = monthly.gather(dt.date(2026, 12, 16), None, tmp_path)
    assert [(x["drawdown"], x["deep"], x["cand"]) for x in g["dd_steps"]] == [(-18, 1, 1), (-12, 1, 1), (-8, 2, 2)]
    assert g["dd_used"] == -8 and g["liquid_n"] == 3 and sorted(x["code"] for x in g["inputs"]) == ["1111", "2222"]
    pct = {x["code"]: x["dd_pct"] for x in g["inputs"]}
    assert pct["1111"] > pct["2222"]
    monkeypatch.setattr(monthly, "screen", lambda m: dict(base, n_picks=1, min_cand_ratio=1.0))
    g2 = monthly.gather(dt.date(2026, 12, 16), None, tmp_path / "b")
    assert g2["dd_used"] == -18 and len(g2["dd_steps"]) == 1


def test_v3_drawdown_score_uses_rank():
    """v3 跌深 15 分＝回落百分位 ×15；v2 維持原公式（迴歸基準不變）。"""
    from insider.analysis import person, scoring
    R = lambda *xs: [{"title": t, "name": n, "held": h * 1000, "pledged": 0} for t, n, h in xs]
    m0 = R(("董事長本人", "甲", 10000))
    m1 = R(("董事長本人", "甲", 11000))
    pa = person.analyze([m0, m0, m1])
    inp = dict(code="9999", name="測試", close=50, ch2m=-5, dd=-10, vol=2000, f2m=0, i2m=0, f10=0, i10=0, yld=3, pe=12,
               pb=1.2, ind="", yoy=10, cum=10, eps=2, opm=10, sh=100000,
               hold=[(10000, 0, 10000), (10000, 0, 10000), (11000, 0, 11000)], tr={"m": 0, "nm": 0, "det": ""}, dd_pct=80.0)
    r = scoring.score_v3(inp, pa)
    assert r["s"]["dd"] == 12.0 and r["v2"]["s"]["dd"] == 0
    assert r["score"] == round(r["s"]["ins"] + 12.0 + r["s"]["fund"] + r["s"]["val"] + r["s"]["inst"] - r["pen_total"], 1)


def test_early_preview_and_diff(tmp_path):
    from insider import early
    from insider.analysis import prototype_io
    ROOT = Path(__file__).resolve().parent.parent
    inputs = prototype_io.load(ROOT / "reference/prototype_2026-12-17")
    g = {"inputs": inputs[:60], "all_n": 1078, "deep_n": 290, "reported_n": 200, "months": ["115/09", "115/10", "115/11"],
         "window": ["2026-10-16", "2026-12-10"], "base_date": "2026-12-10",
         "ctx": {"months": ["9月", "10月", "11月"], "rev_month": "11 月", "start": "10/16", "eps_label": "前三季"}}
    doc = early.build_preview(g, "2026-12", "2026-12-10")
    assert doc["reported_ratio"] == round(200 / 290, 3) and len(doc["preview"]) == 20 and doc["disclaimer"]
    (tmp_path / "early").mkdir()
    (tmp_path / "picks").mkdir()
    import json
    (tmp_path / "early/2026-12.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    g2 = dict(g, inputs=inputs, base_date="2026-12-17")
    out = monthly.run(g2, "2026-12", dt.date(2026, 12, 16), tmp_path, dry=True)
    ed = out["full"]["early_diff"]
    pre = {p["code"] for p in doc["preview"]}
    fin = {p["code"] for p in out["doc"]["picks"]}
    assert {x.split()[0] for x in ed["preview_only"]} == pre - fin
    assert {x.split()[0] for x in ed["final_only"]} == fin - pre
