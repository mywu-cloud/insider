# 04｜每日追蹤

## 目的
入選後每個交易日記錄股價與籌碼，給 MY 看盤用，同時累積回測資料（`docs/06`）。

## 追蹤對象
- `data/picks/current.json` 的 20 檔（當期）。
- 前幾期仍在 60 個交易日追蹤期內的個股也要繼續追（每檔獨立計算，基準是它自己的入選日）。
- 第一期：基準日 **2026-12-17**，追蹤從 **2026-12-18** 開始，上線時需回補。

## 執行時間
交易日 **21:30（台灣時間）**（2026-12-28 由 16:40 改，MY 決定）。2026-12-21 於 17:44 執行時，事前轉讓日報為 0 筆，晚間重抓為 27 筆，法人張數也有小幅更正；當日檔存在就會跳過，所以不可太早抓。非交易日（MI_INDEX 無資料）直接結束，不 commit。

## 每檔每日欄位（`data/daily/YYYY-MM-DD.csv`，一列一檔）
| 欄位 | 說明 |
|---|---|
| date, code, name, cohort | 日期、代號、名稱、所屬期別（如 2026-12） |
| open, high, low, close | 開高低收 |
| chg, chg_pct | 漲跌、漲跌幅（%） |
| vol_lots | 成交量（張） |
| foreign_lots, trust_lots | 外資、投信當日買賣超（張） |
| base_close, base_date | 入選日收盤、入選日 |
| cum_ret | 累積報酬＝close/base_close−1 |
| taiex_cum_ret | 同期加權指數累積報酬 |
| excess_ret | 超額報酬＝cum_ret − taiex_cum_ret |
| day_n | 入選後第幾個交易日 |
| max_ret, min_ret | 入選以來最大漲幅／最大跌幅（以收盤計） |
| stop_flag | 收盤 ≤ base_close×0.9 為 `STOP`；≤×0.95 為 `WATCH`；否則空白 |
| insider_sell_flag | 當日全市場事前轉讓日報中，該公司有「市場賣出」申報 → `SELL`（附申報人身分與張數到 `note`） |
| note | 文字說明 |

另存 `data/daily/index.csv`：date, taiex_close, taiex_chg_pct。

## 每日附帶：全市場事前轉讓日報
- 每個交易日抓 `docs/02` C2（當天一次即可，間隔規則照舊），存 `data/transfers/YYYY-MM-DD.csv`（全市場原始列＋分類欄 `market_sale`）。
- 這份資料同時供月報使用（區間內轉讓），月報不必再回抓。

## 結案
day_n 達 60 時，該檔該期標 `closed`，寫入 `data/backtest/trades.csv`（見 `docs/06`），之後不再每日追蹤。

## 推播摘要（Claude 排程讀取後產生）
- 當日 20 檔漲跌排行（紅漲綠跌）、平均報酬 vs 加權指數。
- 觸發 `STOP`／`WATCH`／`SELL` 的個股清單（橘色）。
- 入選以來累積報酬前 3／後 3。
- 免責聲明。

## 上市與上櫃（2026-12-21）
- 同一份 `data/daily/YYYY-MM-DD.csv` 同時記錄上市與上櫃名單，以 `cohort`（上櫃為 `YYYY-MM-otc`）與新欄位 `market`（L／O）、`bench`（加權指數／櫃買指數）區分。
- 上櫃名單用櫃買中心收盤行情與三大法人；`taiex_cum_ret` 欄沿用舊名，意義為「該市場大盤基準的同期報酬」。
- `data/daily/index.csv` 新增 `tpex_close`、`tpex_chg_pct`（櫃買指數，月查詢一次補齊同月日期）。
- 轉讓日報同時抓上市（SY）與上櫃（OY），存在同一檔並加 `market` 欄。
