"""逐人分析規則的單元測試（人工構造的小案例，驗證每條判斷規則）。"""
from insider.analysis import person


def R(*rows):
    return [{"title": t, "name": n, "held": h * 1000} for t, n, h in rows]


def test_dedupe_and_rep_excluded():
    p = person.people(R(("董事本人", "甲公司", 1000), ("大股東本人", "甲公司", 1000), ("董事之法人代表人", "乙", 50),
                        ("總經理本人", "丙", 10), ("經理本人", "丙", 10)))
    assert set(p) == {"甲公司", "丙"} and p["甲公司"]["held"] == 1000 * 1000
    assert p["甲公司"]["role"] == "director" and p["丙"]["role"] == "ceo"


def test_buy_sell_new_exit():
    t = person.classify(R(("董事長本人", "甲", 1000), ("董事本人", "乙", 500), ("協理本人", "丁", 30)),
                        R(("董事長本人", "甲", 1200), ("董事本人", "乙", 450), ("董事本人", "新人", 9000)))
    src = {m.name: m.src for m in t["moves"]}
    assert src["甲"] == {"BUY": 200_000} and src["乙"] == {"SELL": -50_000}
    assert t["new"] == ["新人"] and t["exit"] == ["丁"]
    assert person.adj_of(t) == 150_000  # 新任者 9,000 張不計入


def test_xr_stock_dividend_removed():
    # 配股 0.8 元＝每股配 0.08 股：持股剛好增加 8% → 全部為 XR
    t = person.classify(R(("董事長本人", "甲", 1000), ("董事本人", "乙", 500), ("董事本人", "丙", 200)),
                        R(("董事長本人", "甲", 1080), ("董事本人", "乙", 590), ("董事本人", "丙", 216)), xr_ratio=0.08)
    src = {m.name: m.src for m in t["moves"]}
    assert src["甲"] == {"XR": 80_000} and src["丙"] == {"XR": 16_000}
    assert src["乙"] == {"XR": 40_000, "BUY": 50_000}  # 配股以外多出的 50 張才算買進


def test_prorata_subscription_inferred_as_ci():
    # 現增按持股比例認購：多人同步增加約 10%，該月無除權 → 推定 CI，降權 0.3
    prev = R(("董事長本人", "甲", 1000), ("董事本人", "乙", 500), ("董事本人", "丙", 300), ("總經理本人", "丁", 100))
    cur = R(("董事長本人", "甲", 1100), ("董事本人", "乙", 550), ("董事本人", "丙", 330), ("總經理本人", "丁", 100))
    t = person.classify(prev, cur)
    assert t["ci_inferred"] and round(t["prorata"], 3) == 0.1
    assert all(set(m.src) <= {"CI"} for m in t["moves"])
    assert person.adj_of(t) == 0.3 * 180_000


def test_eso_small_managers():
    prev = R(("董事長本人", "甲", 1000), ("協理本人", "乙", 30), ("經理本人", "丙", 20), ("財務部門主管本人", "丁", 10))
    cur = R(("董事長本人", "甲", 1000), ("協理本人", "乙", 35), ("經理本人", "丙", 26), ("財務部門主管本人", "丁", 12))
    t = person.classify(prev, cur)
    assert {m.name: m.src for m in t["moves"] if m.src} == {"乙": {"ESO": 5000}, "丙": {"ESO": 6000}, "丁": {"ESO": 2000}}


def test_analyze_cluster_and_who():
    m0 = R(("董事長本人", "甲", 1000), ("董事本人", "乙", 500), ("董事本人", "丙", 300), ("協理本人", "丁", 50))
    mm = R(("董事長本人", "甲", 1000), ("董事本人", "乙", 520), ("董事本人", "丙", 300), ("協理本人", "丁", 50))
    m1 = R(("董事長本人", "甲", 1150), ("董事本人", "乙", 560), ("董事本人", "丙", 310), ("協理本人", "丁", 50))
    a = person.analyze([m0, mm, m1])
    assert a["adj_lots"] == 220 and a["adj_seg"] == [20, 200]
    assert a["cluster_n"] == 3 and a["has_chair_buy"] and a["buyers"][0]["name"] == "甲"
    assert a["opp_share"] is None  # 無歷史 → unknown
    assert round(a["weighted_share"], 3) == round((150 * 1.5 + 60 + 10) / 220, 3)


def test_routine_requires_12_months():
    hist = [R(("協理本人", "甲", 10 + i), ("董事長本人", "乙", 1000)) for i in range(12)]
    f = person.routine_flags(hist)
    assert f["甲"] == "routine" and f["乙"] == "opportunistic"
    assert person.routine_flags(hist[:6]) == {}


def test_score_v3_ci_downweighted_vs_v2():
    """同一家公司：增持全是按比例認購（CI）時，v3 分數應低於 v2，且帶 CI 扣分。"""
    from insider.analysis import scoring
    m0 = R(("董事長本人", "甲", 10000), ("董事本人", "乙", 5000), ("董事本人", "丙", 3000), ("總經理本人", "丁", 1000))
    mm = m0
    m1 = R(("董事長本人", "甲", 11000), ("董事本人", "乙", 5500), ("董事本人", "丙", 3300), ("總經理本人", "丁", 1100))
    pa = person.analyze([m0, mm, m1])
    assert pa["sources"]["CI"] == 1900 and pa["adj_lots"] == 570 and pa["ci_share"] == 1.0
    inp = dict(code="9999", name="測試", close=50, ch2m=-25, dd=-30, vol=2000, f2m=0, i2m=0, f10=0, i10=0, yld=3, pe=12,
               pb=1.2, ind="", yoy=10, cum=10, eps=2, opm=10, sh=100000,
               hold=[(19000, 0, 18000), (19000, 0, 18000), (20900, 0, 19800)], tr={"m": 0, "nm": 0, "det": ""})
    r = scoring.score_v3(inp, pa)
    assert r["v2"]["d_lots"] == 1900 and r["adj_lots"] == 570
    assert "現增私募占比>50%" in r["pen"] and r["score"] < r["v2"]["score"]
    assert r["s"]["ins"] <= 30 and r["rules_version"] == "v3-person"


# ---- 真實資料迴歸（data/insider 回補的 115/08–115/11 觀測站逐人資料） ----
import datetime as _dt
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parent.parent


def _real(code):
    from insider import monthly
    months = monthly.insider_months(_dt.date(2026, 12, 17))
    pi = monthly.person_inputs(_ROOT / "data", code, months, _dt.date(2026, 12, 17))
    return person.analyze(pi["series"], pi["xr"], pi["ci"], pi["history"])


def test_real_known_cases():
    a = _real("2890")   # 永豐金：10/07 現增除權，11 月增加全數為認購（含員工認購）
    assert a["sources"]["CI"] == 25931 and a["sources"]["BUY"] == 0 and a["adj_lots"] == 7779
    a = _real("2614")   # 東森：10 月按比例 +7.74%＝配股 0.8 元（XR）；11 月 +28% 為現增認購（CI）
    assert a["sources"]["XR"] == 1455 and a["sources"]["CI"] == 5610 and a["sources"]["BUY"] == 0
    a = _real("2465")   # 麗臺：11 月大訊科技 +10,000 張＝私募（人工事件表）；原 v2 因重複揭露算成 19,984 張
    assert a["sources"]["CI"] == 10000 and a["buyers"] == []
    a = _real("6277")   # 宏正：+8,000 張來自新任董事，不計入
    assert a["sources"]["NEW"] == 1 and a["adj_lots"] == 0
    a = _real("5469")   # 瀚宇博：大股東華新麗華市場買進
    assert a["sources"]["BUY"] == 10006 and a["buyers"][0]["role"] == "major"


def test_v3_active_writes_v2_shadow_and_daily_tracks_both(tmp_path):
    """v3 為正式版時：正式名單用 v3、另存 v2 對照名單；每日追蹤兩者都追；回測分開統計並有版本對照。"""
    import json, shutil, csv
    from insider import monthly, daily, backtest
    from insider.http import Client
    exec(open(_ROOT / "tests/_v3_fixture.py").read(), globals())  # 產生 g（原型輸入＋真實逐人資料）
    data = tmp_path / "data"
    (data / "picks").mkdir(parents=True)
    shutil.copytree(_ROOT / "data/insider", data / "insider")
    shutil.copytree(_ROOT / "data/events", data / "events")
    out = monthly.run(G, "2026-12", _dt.date(2026, 12, 17), data, active="v3-person")
    assert out["doc"]["rules_version"] == "v3-person" and out["shadow"]["cohort"] == "2026-12-v2"
    v2 = [p["code"] for p in out["shadow"]["picks"]]
    assert v2 == [p["code"] for p in json.loads((_ROOT / "data/picks/2026-12.json").read_text(encoding="utf-8"))["picks"]]
    assert (data / "shadow/2026-12_v2.json").exists()
    # 每日追蹤：兩份名單都追（以 12/18 真實行情）
    (data / "daily").mkdir()
    (data / "daily/index.csv").write_text("date,taiex_close,taiex_chg_pct\n2026-12-17,38267.23,3.8\n", encoding="utf-8")
    paths = daily.Paths(data)
    st = daily.run_day(_dt.date(2026, 12, 18), Client(raw_dir=_ROOT / "tests/fixtures", offline=True), paths)
    rows = list(csv.DictReader(open(data / "daily/2026-12-18.csv", encoding="utf-8")))
    cohorts = {r["cohort"] for r in rows}
    assert cohorts == {"2026-12", "2026-12-v2"}
    s = json.loads((tmp_path / "reports/backtest_summary.json").read_text(encoding="utf-8"))
    assert s["trades"] == 20 and "版本對照（同期）" in s["groups"]


def test_otc_exact_stock_dividend_and_subscription():
    """上櫃除權息表直接給配股率／認購率：配股部分扣除，其餘在現增事件月視為認購。"""
    prev = R(("董事長本人", "甲", 1000), ("董事本人", "乙", 500))
    cur = R(("董事長本人", "甲", 1060), ("董事本人", "乙", 600))
    t = person.classify(prev, cur, xr_event={"kind": "除權息", "stock_ratio": 0.06, "sub_ratio": 0.0})
    src = {m.name: m.src for m in t["moves"]}
    assert src["甲"] == {"XR": 60_000} and src["乙"] == {"XR": 30_000, "BUY": 70_000}
    t = person.classify(prev, cur, xr_event={"kind": "除權", "stock_ratio": 0.0, "sub_ratio": 0.17})
    assert all(set(m.src) == {"CI"} for m in t["moves"])
