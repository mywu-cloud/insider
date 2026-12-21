"""上櫃端到端：月報寫出獨立名單（-otc）→ 每日追蹤以上櫃行情與櫃買指數計算 → 回測分開 → 網站產生上櫃頁。
每日行情使用 tests/fixtures/tpex 的真實回應；名單本身為測試用（以原型輸入換成上櫃代號）。"""
import csv
import datetime as dt
import json
import shutil
from pathlib import Path

from insider import daily, monthly
from insider.analysis import prototype_io
from insider.build import __main__ as build_main
from insider.http import Client

ROOT = Path(__file__).resolve().parent.parent
FX = ROOT / "tests/fixtures/tpex"
OTC = ["3105", "5483", "6488", "8299", "6147", "4966", "8069", "3529", "5347", "8086"]


def otc_g():
    q17 = json.loads((FX / "otc_quotes_2026-12-17.json").read_text(encoding="utf-8"))["tables"][0]["data"]
    close = {r[0]: float(r[2].replace(",", "")) for r in q17}
    inputs = prototype_io.load(ROOT / "reference/prototype_2026-12-17")[:10]
    for x, code in zip(inputs, OTC):
        x["code"] = code
        x["close"] = close.get(code, x["close"])
    return {"market": "O", "inputs": inputs, "all_n": 892, "deep_n": 185, "base_date": "2026-12-17",
            "months": ["115/09", "115/10", "115/11"], "window": ["2026-10-16", "2026-12-17"],
            "ctx": {"months": ["9月", "10月", "11月"], "rev_month": "11 月", "start": "10/16", "eps_label": "前三季",
                    "wk_labels": []}}


def raw_dir(tmp):
    r = tmp / "raw"
    shutil.copytree(ROOT / "tests/fixtures", r)
    (r / "2026-12-18").mkdir(exist_ok=True)
    shutil.copy(FX / "otc_quotes_2026-12-18.json", r / "2026-12-18/tpex_quotes.json")
    shutil.copy(FX / "otc_insti_2026-12-18.json", r / "2026-12-18/tpex_insti.json")
    shutil.copy(FX / "t56sb12_OY_2026-12-18.html", r / "2026-12-18/t56sb12_OY.html")
    (r / "2026-12").mkdir(exist_ok=True)
    shutil.copy(FX / "otc_index_2026-12.json", r / "2026-12/tpex_index_2026-12-18.json")
    return r


def test_otc_end_to_end(tmp_path):
    data = tmp_path / "data"
    shutil.copytree(ROOT / "data", data, ignore=shutil.ignore_patterns("raw", "daily", "backtest", "*otc*"))
    (data / "daily").mkdir()
    (data / "daily/index.csv").write_text("date,taiex_close,taiex_chg_pct\n2026-12-17,38267.23,3.8\n", encoding="utf-8")
    out = monthly.run(otc_g(), "2026-12", dt.date(2026, 12, 17), data, active="v2-2026-12-18")
    doc = out["doc"]
    assert doc["cohort"] == "2026-12-otc" and doc["market"] == "O" and len(doc["picks"]) == 10
    assert doc["screen"]["avg_amt_min_wan"] == 3000 and doc["screen"]["avg_vol_min_lots"] == 100
    assert (data / "picks/2026-12-otc.json").exists() and (data / "picks/current-otc.json").exists()
    assert json.loads((data / "picks/current.json").read_text(encoding="utf-8"))["cohort"] == "2026-12"  # 上市不受影響

    st = daily.run_day(dt.date(2026, 12, 18), Client(raw_dir=raw_dir(tmp_path), offline=True), daily.Paths(data))
    assert st["result"] == "ok" and st["transfers_O"] == 4
    rows = list(csv.DictReader(open(data / "daily/2026-12-18.csv", encoding="utf-8")))
    otc = {r["code"]: r for r in rows if r["cohort"] == "2026-12-otc"}
    lst = [r for r in rows if r["cohort"] == "2026-12"]
    assert len(lst) == 20 and set(otc) <= set(OTC) and len(otc) == 10
    w = otc["3105"]   # 穩懋 12/17 585 → 12/18 586
    assert w["market"] == "O" and w["bench"] == "櫃買指數" and float(w["close"]) == 586.0
    assert abs(float(w["cum_ret"]) - (586 / 585 - 1)) < 1e-6 and w["taiex_cum_ret"] != ""
    assert w["foreign_lots"] == "7580" and w["trust_lots"] == "1252"
    idx = {r["date"]: r for r in csv.DictReader(open(data / "daily/index.csv", encoding="utf-8"))}
    assert idx["2026-12-17"]["tpex_close"] and idx["2026-12-18"]["tpex_close"]
    tr = list(csv.DictReader(open(data / "transfers/2026-12-18.csv", encoding="utf-8")))
    assert {r["market"] for r in tr} == {"L", "O"} and sum(r["market"] == "O" for r in tr) == 4
    assert (tmp_path / "reports/backtest_summary-otc.json").exists()
    s = json.loads((tmp_path / "reports/backtest_summary.json").read_text(encoding="utf-8"))
    assert s["market"] == "L" and s["trades"] == 20   # 上市統計不含上櫃

    assert build_main.main(["--data-dir", str(data), "--out-dir", str(tmp_path)]) == 0
    h = (tmp_path / "site/otc/index.html").read_text(encoding="utf-8")
    assert "上櫃精選 10 檔" in h and "日均成交金額 ≥3,000 萬元" in h and "櫃買指數" in h and 'href="../"' in h
    assert "__" not in h.replace("__proto__", "")
    assert 'href="otc/"' in (tmp_path / "site/index.html").read_text(encoding="utf-8")
    assert (tmp_path / "site/otc/downloads/picks_2026-12-otc.csv").exists()
    assert (tmp_path / "reports/台股董監事等內部人加碼_上櫃精選10檔_2026-12-otc.xlsx").exists()


def test_trading_days_retries_failed_day_and_never_treats_it_as_holiday(monkeypatch):
    import datetime as dt
    import pytest
    from insider import monthly
    from insider.http import FetchError

    calls = {}

    def fake(c, d, market):
        calls[d] = calls.get(d, 0) + 1
        if d == dt.date(2026, 12, 15) and calls[d] == 1:
            raise FetchError("逾時")
        return {"1234": {}}

    class C:
        offline = False
        def sleep(self, s): pass

    monkeypatch.setattr(monthly, "day_quotes", fake)
    days = monthly.trading_days(C(), dt.date(2026, 12, 14), dt.date(2026, 12, 16), "O")
    assert [d for d, _ in days] == [dt.date(2026, 12, 14), dt.date(2026, 12, 15), dt.date(2026, 12, 16)]

    def always_fail(c, d, market):
        raise FetchError("逾時")
    monkeypatch.setattr(monthly, "day_quotes", always_fail)
    with pytest.raises(FetchError):
        monthly.trading_days(C(), dt.date(2026, 12, 14), dt.date(2026, 12, 14), "O")
