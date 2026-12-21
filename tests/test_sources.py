"""資料來源解析器的離線測試（使用 tests/fixtures 的真實回應）。"""
import json
from pathlib import Path

import pytest

from insider.http import Client, FetchError
from insider.sources import mops, openapi, twse
from insider.util import roc_to_date, sign_from_html

FX = Path(__file__).parent / "fixtures"
D = "2026-12-18"


def load(name):
    p = FX / D / name
    return json.loads(p.read_text(encoding="utf-8")) if p.suffix == ".json" else p.read_text(encoding="utf-8")


def test_sign_from_html():
    assert sign_from_html("<p style= color:red>+</p>") == 1
    assert sign_from_html("<p style ='color:green'>-</p>") == -1
    assert sign_from_html(" ") == 0


def test_roc_to_date():
    assert roc_to_date("115/12/18").isoformat() == "2026-12-18"
    assert roc_to_date("abc") is None


def test_mi_index():
    mi = twse.parse_mi_index(load("MI_INDEX.json"))
    p = mi["prices"]
    assert "0050" not in p  # ETF 不是普通股
    assert p["6191"]["close"] == 72.3 and p["6191"]["chg"] == -0.1
    assert p["6191"]["vol_lots"] == 1447
    assert p["2465"]["chg"] == 10.0 and p["2465"]["chg_pct"] == round(10 / 102.5 * 100, 2)
    assert p["2330"]["close"] == 2125.0
    assert mi["taiex"] == {"close": 38437.38, "chg": 170.15, "chg_pct": 0.44}


def test_mi_index_non_trading_day():
    assert twse.parse_mi_index({"stat": "很抱歉，沒有符合條件的資料!"}) is None
    assert twse.parse_mi_index({"stat": "OK", "tables": []}) is None


def test_t86():
    t = twse.parse_t86(load("T86.json"))
    assert t["6191"] == {"foreign_lots": 300, "trust_lots": 3}
    assert t["2890"] == {"foreign_lots": 37736, "trust_lots": -46921}
    assert t["7788"]["foreign_lots"] == -4


def test_t56sb12():
    rows = mops.parse_t56sb12(load("t56sb12_SY.html"))
    assert len(rows) == 17
    big = [r for r in rows if r["code"] == "2535"]
    assert len(big) == 2 and all(r["market_sale"] for r in big)
    assert big[1]["person"] == "王人正" and big[1]["shares_total"] == 12058138
    gift = rows[0]
    assert gift["method"] == "贈與" and gift["market_sale"] is False and gift["date"] == "2026-12-18"
    assert sum(r["code"] == "2464" for r in rows) == 14


def test_t56sb12_excludes_cancelled():
    cells = ["撤銷", "115/12/18", "1234", "測試", "董事本人", "某人", "一般交易", "", "", "", "1", "0", "1,000", "0", "0", "0", "x", ""]
    html = "<table><tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr></table>"
    assert mops.parse_t56sb12(html) == []


def test_market_sale_classification():
    assert mops.is_market_sale("一般交易(每日得轉讓股數限制)")
    assert mops.is_market_sale("盤後定價交易")
    assert not mops.is_market_sale("洽特定人")
    assert not mops.is_market_sale("信託")


def test_stapap1_parse():
    j = {"result": {"parentCompany": {"data": [["董事長本人", "王某", "1,000", "2,000", "0", "0.00%", "0", "0", "0.00%"]]}}}
    r = mops.parse_stapap1(j)[0]
    assert r["title"] == "董事長本人" and r["held"] == 2000 and r["pledge_pct"] == 0.0


def test_openapi_parsers_by_column_name():
    rows = [{"公司代號": "2330", "資料年月": "11511", "職稱": "董事長本人", "姓名": "某", "選任時持股": "1", "目前持股": "2",
             "設質股數": "0", "設質股數佔持股比例": "0.00", "內部人關係人目前持股合計": "2"}]
    assert openapi.parse_t187ap11(rows)["2330"]["rows"][0]["held"] == 2


def test_client_offline_raw(tmp_path):
    c = Client(raw_dir=FX, offline=True)
    assert "三大法人" in c.text("GET", "http://x", key=f"{D}/T86.json")
    with pytest.raises(FetchError):
        c.text("GET", "http://x", key="no/such.json")


def test_client_waf_pause(monkeypatch):
    calls, slept = [], []

    class R:
        status_code = 200
        text = "<html>因為安全性考量，暫停服務</html>"

        def raise_for_status(self):
            pass

    c = Client()
    c.sleep = lambda s: slept.append(s)
    monkeypatch.setattr(c.session, "request", lambda *a, **k: calls.append(1) or R())
    with pytest.raises(FetchError):
        c.text("POST", "https://mopsov.twse.com.tw/mops/web/ajax_t56sb12", key="k")
    assert len(calls) == 2 and 90 in slept


def test_stapap1_real_fixture_and_aggregate():
    from insider.analysis import holdings
    j = json.loads((FX / "stapap1/6191_11511.json").read_text(encoding="utf-8"))
    rows = mops.parse_stapap1(j)
    assert len(rows) == 28 and rows[0]["title"] == "董事長本人" and rows[0]["held"] == 6843891
    assert rows[0]["family"] == 15000 and rows[0]["pledge_pct"] == 0.0
    agg = holdings.aggregate(rows)
    # 2026-12 原型口徑（hold.txt：817178 張、dir 611330 張）
    assert agg["self"] == 817178 and agg["dir_raw"] == 611330 and agg["pledged"] == 0
    # 去重後與觀測站官方合計一致
    total = mops.parse_stapap1_total(j)
    assert agg["dir"] == round(total["allDirectorSupervisor"][0] / 1000) == 208921
    roles = {r["title"]: holdings.role_of(r["title"]) for r in rows}
    assert roles["董事之法人代表人"] == "rep" and roles["獨立董事本人"] == "indep" and roles["大股東本人"] == "major"
    assert roles["總經理本人"] == "ceo" and roles["副總經理本人"] == "exec" and roles["財務部門主管本人"] == "cfo"
    assert roles["董事長本人"] == "chair" and roles["董事本人"] == "director"


def test_openapi_real_fixtures():
    """2026-12-21 GitHub Actions 探測取得的真實樣本（各端點第一筆）。"""
    j = lambda n: json.loads((FX / f"openapi/{n}.json").read_text(encoding="utf-8"))
    a11 = openapi.parse_t187ap11(j("t187ap11_L"))["1101"]
    r = a11["rows"][0]
    assert a11["ym"] == "11511" and r["title"] == "董事長本人"
    assert r["elected"] == 3335997 and r["held"] == 3835997 and r["pledge_pct"] == 0.0 and r["family"] == 0
    a05 = openapi.parse_t187ap05(j("t187ap05_L"))["1101"]
    assert a05["ym"] == "11511" and round(a05["yoy"], 1) == 6.4 and round(a05["cum_yoy"], 1) == 5.1  # 與原型 fund.txt 一致
    a14 = openapi.parse_t187ap14(j("t187ap14_L"))["1101"]
    assert a14["eps"] == 0.63 and round(a14["op"] / a14["rev"] * 100, 1) == 8.5  # 原型營益率 8.5%
    a03 = openapi.parse_t187ap03(j("t187ap03_L"))["1101"]
    assert round(a03["shares"] / 1000) == 7523182  # 與原型股數（張）一致
    assert a03["capital"] == 77231817420  # 含特別股；級距用實收資本額（docs/02 D5）
