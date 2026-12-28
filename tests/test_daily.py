"""每日追蹤的端到端測試：用 2026-12-18 真實回應跑一天，檢查算出的欄位。"""
import csv
import json
import shutil
from pathlib import Path

from insider import daily
from insider.http import Client

ROOT = Path(__file__).resolve().parent.parent
FX = Path(__file__).parent / "fixtures"


def setup_data(tmp_path):
    data = tmp_path / "data"
    (data / "picks").mkdir(parents=True)
    shutil.copy(ROOT / "data/picks/2026-12.json", data / "picks/2026-12.json")
    shutil.copy(ROOT / "data/picks/2026-12.json", data / "picks/current.json")
    (data / "daily").mkdir()
    (data / "daily/index.csv").write_text("date,taiex_close,taiex_chg_pct\n2026-12-17,38267.23,3.8\n", encoding="utf-8")
    return daily.Paths(data)


def read(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_run_day_2026_12_18(tmp_path):
    import datetime as dt
    paths = setup_data(tmp_path)
    st = daily.run_day(dt.date(2026, 12, 18), Client(raw_dir=FX, offline=True), paths)
    assert st["result"] == "ok" and st["tracked"] == 20
    rows = {r["code"]: r for r in read(paths.daily / "2026-12-18.csv")}
    assert len(rows) == 20  # current.json 不重複計算
    r = rows["6191"]
    assert r["close"] == "72.3" and r["day_n"] == "1" and r["foreign_lots"] == "300" and r["trust_lots"] == "3"
    assert abs(float(r["cum_ret"]) - (72.3 / 72.4 - 1)) < 1e-6
    assert abs(float(r["taiex_cum_ret"]) - (38437.38 / 38267.23 - 1)) < 1e-6
    assert abs(float(r["excess_ret"]) - (float(r["cum_ret"]) - float(r["taiex_cum_ret"]))) < 1e-6
    # 8021 收 217.5，基準 231 → 跌 5.8% → WATCH
    assert rows["8021"]["stop_flag"] == "WATCH"
    assert rows["6191"]["stop_flag"] == ""
    # 全部入選股的收盤＝基準價＋當日漲跌（驗證基準價與行情一致）
    picks = json.loads((ROOT / "data/picks/2026-12.json").read_text(encoding="utf-8"))["picks"]
    for p in picks:
        x = rows[p["code"]]
        assert abs(float(x["close"]) - float(x["chg"]) - p["base_close"]) < 1e-6, p["code"]
    # 轉讓日報與指數
    assert len(read(paths.transfers / "2026-12-18.csv")) == 17
    assert read(paths.daily / "index.csv")[-1]["taiex_close"] == "38437.38"
    trades = read(paths.backtest / "trades.csv")
    assert len(trades) == 20 and all(t["status"] == "open" for t in trades)
    # 重複執行直接跳過
    assert daily.run_day(dt.date(2026, 12, 18), Client(raw_dir=FX, offline=True), paths)["result"] == "skip_exists"


def test_non_trading_day(tmp_path):
    import datetime as dt
    paths = setup_data(tmp_path)
    raw = tmp_path / "raw" / "2026-12-19"
    raw.mkdir(parents=True)
    (raw / "MI_INDEX.json").write_text(json.dumps({"stat": "很抱歉，沒有符合條件的資料!"}), encoding="utf-8")
    st = daily.run_day(dt.date(2026, 12, 19), Client(raw_dir=tmp_path / "raw", offline=True), paths)
    assert st["result"] == "non_trading_day"
    assert not (paths.daily / "2026-12-19.csv").exists()


def test_build_rows_stop_sell_and_close():
    cohorts = [{"cohort": "2026-12", "selected_on": "2026-12-17",
                "picks": [{"code": "1111", "name": "甲", "base_close": 100.0, "base_date": "2026-12-17"}]}]
    index = {"2026-12-17": {"taiex_close": "100"}}
    prices = {"1111": {"close": 89.0, "chg": -1.0}}
    tr = [{"code": "1111", "market_sale": True, "role": "董事本人", "person": "某", "shares_total": 50000,
           "method": "一般交易", "period": "x"}]
    rows = daily.build_rows("2026-12-18", cohorts, prices, {}, index, 101.0, {}, tr)
    r = rows[0]
    assert r["stop_flag"] == "STOP" and r["insider_sell_flag"] == "SELL" and "50 張" in r["note"]
    assert r["foreign_lots"] == 0
    # 已到第 60 日的不再追蹤
    hist = {("2026-12", "1111"): [{"day_n": "60", "cum_ret": "0.1"}]}
    assert daily.build_rows("2026-12-18", cohorts, prices, {}, index, 101.0, hist, []) == []


def test_missing_data_marked_not_guessed():
    cohorts = [{"cohort": "2026-12", "selected_on": "2026-12-17",
                "picks": [{"code": "1111", "name": "甲", "base_close": 100.0}]}]
    rows = daily.build_rows("2026-12-18", cohorts, {}, None, {}, None, {}, None)
    r = rows[0]
    assert "close" not in r and "cum_ret" not in r
    assert "行情資料暫缺" in r["note"] and "法人資料暫缺" in r["note"] and "轉讓日報暫缺" in r["note"]


def test_backtest_summary(tmp_path):
    from insider import backtest
    data = tmp_path / "data"
    (data / "backtest").mkdir(parents=True)
    rows = []
    for i in range(12):
        rows.append({k: "" for k in daily.TRADE_FIELDS} | {
            "cohort": "2026-12", "code": f"{1000 + i}", "name": "x", "tier": "S1 小型" if i < 6 else "S5 大型",
            "score": str(80 - i), "pattern": "連續加碼" if i % 2 else "單月加碼", "pledge_up": "false",
            "market_sale": "true" if i == 0 else "false", "ret_5d": str((i - 5) / 100), "excess_5d": str((i - 6) / 100),
            "status": "open"})
    with open(data / "backtest/trades.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=daily.TRADE_FIELDS)
        w.writeheader()
        w.writerows(rows)
    s = backtest.summarize(data, tmp_path / "reports")
    o = s["overall"]["5d"]
    assert o["n"] == 12 and o["note"] == "樣本不足" and o["win_rate"] == round(6 / 12, 4)
    assert abs(o["mean"] - sum((i - 5) / 100 for i in range(12)) / 12) < 1e-9
    assert s["groups"]["分數"]["前半（分數較高）"]["5d"]["n"] == 6
    assert s["groups"]["風險訊號"]["有設質上升或市場賣出"]["5d"]["n"] == 1
    assert s["groups"]["群聚"].startswith("資料暫缺")
    assert s["overall"]["20d"] == {"n": 0}


def test_data_day_after_midnight():
    """排程延遲到隔天凌晨時，要抓的是前一個交易日。"""
    import datetime as dt
    from insider.util import data_day
    assert data_day(dt.datetime(2026, 12, 23, 0, 7)) == dt.date(2026, 12, 22)
    assert data_day(dt.datetime(2026, 12, 26, 1, 30)) == dt.date(2026, 12, 25)   # 週六凌晨 → 週五
    assert data_day(dt.datetime(2026, 12, 22, 16, 40)) == dt.date(2026, 12, 22)
