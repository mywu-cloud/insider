# 06｜回測統計

## 目的
學術研究的平均效果不等於這套條件在台股當前盤勢有效。用每期實際入選股的後續表現，驗證哪些條件真的有用、哪些可以拿掉。

## 交易紀錄 `data/backtest/trades.csv`
每期每檔一列（入選即建立，結案時補齊）：
cohort, code, name, tier, score, rules_version, base_date, base_close, pattern, cluster_n, routine_share, ci_share, pledge_up, market_sale, stop_hit_day, ret_5d, ret_20d, ret_60d, taiex_5d, taiex_20d, taiex_60d, excess_5d, excess_20d, excess_60d, max_drawdown_60d, status(open/closed)

- 報酬以收盤對收盤；尚未到期的欄位留空。
- 停損不實際出場，只記錄第一次觸發 −10% 的交易日（`stop_hit_day`），另算「若停損出場」的報酬 `ret_60d_with_stop`。

## 統計報表 `reports/backtest_summary.json`（每日更新）
對已結案（與已到期的 5／20 日）樣本計算：平均、中位數、勝率（>0）、超額報酬勝率、t 值、樣本數。

### 分組比較
| 分組 | 比較 |
|---|---|
| 型態 | 連續加碼 vs 單月加碼 vs 增減互見 |
| 群聚 | ≥3 人 vs 2 人 vs 1 人 |
| 誰買 | 有董事長／總經理 BUY vs 沒有 |
| 例行性 | opportunistic 為主 vs routine／unknown |
| 增加來源 | BUY 為主 vs CI（現增私募）為主 |
| 風險訊號 | 有設質上升／市場賣出 vs 沒有 |
| 規模 | S1–S3 vs S4–S5 vs S6–S7 |
| 分數 | 前 10 名 vs 後 10 名 |
| 跌深 | 回落 18–30% vs >30% |

## 解讀原則
- 樣本少於 30 時只列數字，不下結論（摘要要寫「樣本不足」）。
- 累積 6～12 期後，在月報摘要加一段「規則檢討建議」：哪個分組長期無超額報酬，就建議 MY 調整或拿掉該條件（**由 MY 決定，不自動改規則**）。

## 版本對照（2026-12-21 新增）
自 2027-01 起正式名單改用 v3（逐人分析）。每期同時把 v2 前 20 名存成對照名單 `data/shadow/YYYY-MM_v2.json`（期別 `YYYY-MM-v2`），
每日追蹤與 trades.csv 一併記錄，但不列入正式統計（`overall`、各分組）。`reports/backtest_summary.json` 的
「版本對照（同期）」分組比較同期的 v3 正式名單與 v2 對照名單。樣本少於 30 時只列數字，累積數期後再由 MY 判斷是否沿用 v3。

## 上市與上櫃分開統計（2026-12-21）
- `reports/backtest_summary.json`（上市）、`reports/backtest_summary-otc.json`（上櫃）；`data/backtest/trades.csv` 共用，以期別區分。
- 「分數」分組改為各期「前半 vs 後半」（上櫃一期只有 10 檔）。
