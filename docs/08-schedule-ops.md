# 08｜時程與維運

## 每月時程（台灣時間）
| 時間 | 工作 | 執行者 |
|---|---|---|
| 每個交易日 21:30 | 每日追蹤＋全市場事前轉讓日報 | GitHub Actions `daily.yml` |
| 每月 10 日 16:50 | 早鳥初篩（預覽名單） | GitHub Actions `early.yml` |
| 每月 16 日 16:25 | 完整月報、逐人分析、選股、更新 current.json | GitHub Actions `monthly.yml` |
| 每月 16 日 17:30 | 讀 repo 結果 → 上傳 Drive、推播月報摘要 | Claude 雲端排程（不需 MY 電腦） |
| 每個交易日 17:20 | 讀 repo 結果 → 推播每日追蹤摘要 | Claude 雲端排程 |
| 入選後第 60 個交易日 | 結案、寫入回測 | `daily.yml` 內處理 |

## cron（GitHub Actions 用 UTC）
- daily：`30 13 * * 1-5`（21:30 台灣；2026-12-28 由 16:40 改）
- early：`50 8 10 * *`
- monthly：`25 8 16 * *`
- 若 10、16 日遇週末或連假：仍執行（月報資料不受交易日影響），股價用前一交易日。

## GitHub 內建排程延遲的備援
MY 現有的 Claude 排程（每個交易日 20:43、21:17）已在用 `gh workflow run` 觸發多個 repo 的 workflow，因為 GitHub 內建 cron 延遲嚴重。上線後：
- 三個 workflow 都要支援 `workflow_dispatch`（參數：`date`、`month`、`backfill`）。
- 請 MY 把 `mywu-cloud/insider` 的 `daily.yml` 加入那兩個觸發排程（作為補跑）；workflow 要能偵測「當日資料已存在」而直接結束，避免重複。

### 排程跨過午夜（2026-12-28 修正）
2026-12-22 的每日追蹤缺漏：12/22 的內建排程延遲到 12/23 00:07 才執行，程式以「今天」（12/23，尚未開盤）判定為非交易日。
修正後，沒指定日期且在台灣時間 15:00 前執行時，改抓前一天（`util.data_day`）。
漏掉較早的日子時，後面各日的 `day_n` 會少算，補抓必須連同之後的日子一起重算：`--backfill 漏掉的日期 --date 最新日期 --force`。

## 與現有 Claude 排程的關係
- 現有排程「台股跌深＋內部人加碼精選20檔（每月16日 16:25）」目前用 MY 的 Chrome 直接抓資料、在雲端產出報表。
- 本 repo 的 `monthly.yml` 穩定運作 2 期後，把該排程改為：讀取本 repo `data/picks/current.json`、`reports/*.xlsx`、`site/index.html` → 上傳 Drive → 推播摘要。**改排程由 MY 決定**。

## 境外 IP 風險（第一優先驗證）
GitHub-hosted runner 在美國。證交所／觀測站是否擋境外 IP 未知。
1. 第一個 PR 加 `probe.yml`（workflow_dispatch），對每個端點各打一次，輸出狀態碼與筆數。
2. 結果寫回本文件。
3. 若被擋：
   - 方案 A：self-hosted runner 裝在 MY 的 Mac（需 MY 同意與設定）。
   - 方案 B：維持 Claude 排程＋MY 的 Chrome 抓資料，把抓到的原始資料 commit 進本 repo，Actions 只負責計算與產出。

### 實測紀錄
| 日期 | runner | 結果 |
|---|---|---|
| 2026-12-21 | GitHub-hosted（ubuntu-latest，美國） | ✅ **13 個端點全部可用、未遇 WAF**：MI_INDEX 1,095 檔、T86 1,355、BWIBBU_d 1,091、TWT49U 81、t187ap11_L 27,518 列（資料年月 11511）、t187ap05_L 1,090、t187ap14_L 1,092、t187ap03_L 1,102、t187ap12_L 17、stapap1（2330）42 列、t56sb12 17 筆（測試日 2026-12-18，run 50731112862）。**結論：不需要 self-hosted runner 或方案 B。** |

備註：Claude 的雲端工作區連不到證交所／觀測站（網路白名單），2026-12-18 的回補是用 MY 的 Chrome 擷取原始回應，再以 `python -m insider.daily --raw-dir tests/fixtures --offline` 計算；方案 B 可沿用同一條路（原始回應放 `--raw-dir`）。

## 失敗處理
- 任一端點失敗：重試 3 次（指數退避）；仍失敗則該欄標「資料暫缺」，workflow 不中斷，摘要註明。
- 觀測站 WAF：見 `docs/02`。
- 每次執行寫 `logs/YYYY-MM-DD.json`（各端點狀態、筆數、耗時）。

## 上櫃（2026-12-21）
- `monthly.yml`、`early.yml` 預設依序執行上市與上櫃（`--market all`）；一個市場失敗不影響另一個，提交步驟 `if: always()`，timeout 240 分。
- 上櫃首次月報需要回補候選公司 12 個月逐人資料（約 50 家 × 12 月），會比上市多花約 15～20 分鐘；之後每月只補新月份。
- `daily.yml` 每天同時處理上市與上櫃名單（沒有上櫃名單時不抓上櫃行情）。
- 實測紀錄（run 於 probe/tpex 分支）：櫃買收盤行情、三大法人、本益比、櫃買指數、除權息、OpenAPI 4 個資料集、觀測站 stapap1（上櫃代號）、t56sb12 `OY` 皆可用。
