# 09｜資料夾結構與 schema

```
insider/                     Python package
  sources/ twse.py openapi.py mops.py
  monthly.py early.py daily.py backtest.py
  analysis/ person.py scoring.py tiers.py
  build/ html.py xlsx.py
config/
  tiers.yaml                 規模級距、base、合理區間
  scoring.yaml               配分、門檻、扣分（v2、v3 兩版）
data/
  picks/YYYY-MM.json         上市每期正式名單（不可覆寫已發布期）
  picks/YYYY-MM-otc.json     上櫃每期正式名單
  picks/current.json         上市當期名單（複本）；上櫃為 current-otc.json
  events/                    除權息資料（上市 twt49u_*.json、上櫃 tpex_exright_*.json）
  shadow/YYYY-MM_v2.json     v3 正式期間的 v2 對照名單（期別 YYYY-MM-v2，只供追蹤與回測比較）
  monthly/YYYY-MM.json       完整候選池報告（含逐人分析、v2/v3 對照分數）
  early/YYYY-MM.json         早鳥預覽
  insider/YYYY-MM/CODE.json  該月 stapap1 逐人原始資料（快取，避免重查）
  transfers/YYYY-MM-DD.csv   全市場事前轉讓日報
  daily/YYYY-MM-DD.csv       每日追蹤
  daily/index.csv            加權指數
  backtest/trades.csv        回測交易紀錄
  raw/                       其他原始回應快取（gitignore 大檔）
reports/                     Excel、backtest_summary.json
site/index.html              上市儀表板（site/otc/index.html 為上櫃）；各自 downloads/
index.html                   Cloudflare Pages 首頁，導向 site/
logs/
reference/                   2026-12 原型與樣本輸出（唯讀）
tests/fixtures/              各端點真實回應樣本
```

## picks/YYYY-MM.json
```json
{
  "cohort": "2026-12",
  "selected_on": "2026-12-17",
  "insider_months": ["115/09","115/10","115/11"],
  "price_window": ["2026-10-16","2026-12-17"],
  "rules_version": "v2-2026-12-18",
  "funnel": {"all":1078,"deep":290,"cand":82,"picked":20},
  "picks": [
    {"rank":1,"code":"6191","name":"精成科","theme":"PCB（華新集團）","tier":"S4 中大型",
     "score":70.1,"pattern":"連續加碼","base_date":"2026-12-17","base_close":72.4,
     "insider_lots":[816070,816239,817178],"pledge_pct":[0.0,0.0,0.0],
     "d_lots":1108,"eq_pct":0.776,"note":"…",
     "adj_lots":null,"sources":{"BUY":null,"XR":null,"CI":null,"ESO":null,"NEW":null},
     "buyers":[{"role":"chair","name":"…","lots":0,"routine":"unknown"}],"cluster_n":null}
  ],
  "excluded": [{"code":"3532","reason":"本益比 167 倍"}]
}
```
v2 期的 `adj_lots`、`sources`、`buyers`、`cluster_n` 為 null（尚未做逐人分析）。現有 `data/picks/2026-12.json` 只含 v2 欄位，可由 `reference/` 原型補齊 funnel 與 excluded。

## insider/YYYY-MM/CODE.json
```json
{"code":"2330","ym":"115/11","fetched_at":"2026-12-16T16:30:00+08:00",
 "rows":[{"title":"董事長本人","role":"chair","name":"…","elected":0,"held":0,"pledged":0,"pledge_pct":0.0,"family":0}]}
```

## transfers/YYYY-MM-DD.csv
date, code, name, role, person, method, market_sale(bool), shares_own, shares_trust, shares_total, period, change_status

## daily/YYYY-MM-DD.csv
見 `docs/04`。

## backtest/trades.csv
見 `docs/06`。
