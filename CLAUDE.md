# CLAUDE.md — 給 Claude Code 的工作說明

## 專案擁有者與慣例
- 擁有者：MY（台股投資人／分析師，高雄），全程使用**台灣繁體中文**（程式註解、commit 訊息、輸出文字、回覆）。
- 台股色彩慣例：**紅＝上漲／買超／增加，綠＝下跌／賣超／減少**，橘＝風險警示。
- 本專案輸出一律**淺色背景**（MY 對本專案明確指定，覆蓋他一般偏好的深色）。
- 所有投資相關輸出都要附**免責聲明**（僅供研究參考，不構成投資建議）。
- 數字只能用實際抓到的資料；抓不到就寫「資料暫缺」，**絕不估計或捏造**。
- 合併 PR、改排程、改選股規則（`config/scoring.yaml` 的 `active`、`screen*`）前先問 MY。

## 先讀這些
1. `README.md` → 全貌與現況
2. `docs/02-data-sources.md` → 端點都已實測（上市、上櫃、觀測站），照抄參數即可，別重新猜
3. `docs/03-screening-scoring.md` → 篩選、逐人分析、評分規則（數字公式要和 Excel 公式一致）
4. `docs/09-data-model.md` → 檔案 schema
5. `reference/` → 2026-12 原型與 MY 認可的樣本（唯讀；`tests/fixtures/monthly_2026-12/expected.json` 是 v2 迴歸標準答案）

## 程式結構
| 模組 | 用途 |
|---|---|
| `insider/http.py` | 重試、各主機節流、觀測站 WAF 偵測與暫停、原始回應離線讀取（`--raw-dir`） |
| `insider/sources/` | `twse.py`（上市）、`tpex.py`（上櫃）、`openapi.py`（TWSE／TPEx OpenAPI 解析，中英文欄名都支援）、`mops.py`（stapap1、t56sb12） |
| `insider/markets.py` | 市場定義：`L` 上市、`O` 上櫃；期別、檔名、篩選條件 |
| `insider/analysis/` | `scoring.py`（v2、v3 評分與剔除）、`person.py`（逐人分析）、`holdings.py`（職稱分類、彙總）、`tiers.py`、`texts.py` |
| `insider/monthly.py`、`early.py`、`daily.py`、`backtest.py`、`backfill.py` | 月報、早鳥、每日追蹤、回測、逐人資料回補（皆支援 `--market`） |
| `insider/build/` | 儀表板（`template.html`＋`html.py`）、Excel（`xlsx.py`）、下載檔（`downloads.py`）、方法與說明（`method.py`，網頁與 Excel 共用） |

## 已做的決定（MY 確認）
- **2026-12-21**：三大功能（每日追蹤＋回測、10 日早鳥、逐人分析）都要做。
- **2026-12-21**：2027-01 起正式選股改用 **v3（逐人分析）**；v3 正式期間每期另存 **v2 同檔數對照名單**（`data/shadow/`，只供回測比較）。
- **2026-12-21**：納入**上櫃**，與上市**分開**選股、追蹤、回測、網頁。上櫃條件：回落 ≥18%、**日均成交金額 ≥3,000 萬元＋日均量 ≥100 張**、取 **10 檔**、比較基準櫃買指數。上市維持日均量 ≥1,000 張、取 20 檔。
- **2026-12-21**：網站、Excel、檔名的名稱改為「**董監事等內部人加碼**」（不再用「跌深」：那只是近兩個月市場回檔的結果）；篩選條件（回落 ≥18%）暫不變。
- **2026-12-22**：回落門檻改為**階梯式放寬**（−18% → −12% → −8%，候選 < 精選檔數 ×1.5 才放寬）；v3 跌深計分改用回落百分位 ×15。依據：過去 12 期研究掃描（`scripts/insider_scan.py`，見 docs/03）。
- 已發布的 `data/picks/YYYY-MM*.json` 不覆寫（2026-12 第一期為 v2 規則）。
- 儀表板「排行總表」右側明細維持固定顯示，MY 試用後再決定是否改成滑出式。
- 舊的每月 16 日 Chrome 月報排程仍開著；跑滿 2 期（2027-02-16）後提醒 MY 決定處理方式（已設 2027-02-17 提醒）。

## 重要陷阱（實測）
- **公開資訊觀測站 WAF**：並行查詢或間隔太短會被擋（「因為安全性考量」）。**只能單執行緒**，stapap1 間隔 ≥1.3 秒、t56sb12 ≥2.5 秒；被擋暫停 10 分鐘／90 秒。
- **境外 IP**：2026-12-21 實測 GitHub-hosted runner 可直連證交所、櫃買中心、OpenAPI、觀測站；本工作區（Claude 雲端）**連不到**，需要真實回應時用 GitHub Actions 分支 workflow 擷取（例：`probe/**`、`trial/**`）。
- **董監持股率可能 >100%**：法人董事多席重複揭露。dir 以姓名去重（與觀測站官方合計一致）；v2 原型口徑另存 `dir_raw`。
- **「增加」多數不是市場買進**：配股、現增、私募、改選、員工認股都會增加持股，依 `docs/03` 逐人分類。
- **配股／現增判斷**：上市 TWT49U 沒有配股率欄，用「同月多人按比例增加」對照除權價跌幅推算；上櫃除權息表直接有「每仟股無償配股」「按持股比例仟股認購」。私募記在 `config/events.yaml`（附來源）。
- **OpenAPI 只提供最新期**；歷史月份用觀測站 stapap1。TWSE `t187ap11_L` 欄名「選任時持股 」帶尾端空白；比例欄是「0.00%」字串。TPEx `03_O`、`14_O` 用英文欄名（`IssueShares`、`Paidin.Capital.NTDollars`、`基本每股盈餘`）。
- **stapap1 欄位**：第 6～8 欄是「內部人關係人目前持股合計、關係人設質股數、關係人設質比例」。
- **t56sb12**：上市 `report=SY` 18 欄、上櫃 `report=OY` 17 欄（少「是否申報持股未完成轉讓」）。
- **櫃買收盤行情**：用 `/www/zh-tw/afterTrading/otc`（舊 `stk_quote_result.php` 會逾時、`dailyQ` 404）。
- **櫃買網站常逾時**：2026-12-21 試跑 30 秒逾時多次 → 櫃買請求放寬 90 秒、OpenAPI 120 秒；抓不到的交易日**不可當休市**，月報會最後重試一輪，仍失敗就中止該市場。
- **申報轉讓是「預定」**，不代表已成交。

## Git 規範
- 預設分支 `main`；功能開分支 `feat/xxx`、修正 `fix/xxx`，PR 合併（合併前問 MY）。
- 資料 commit 由 Actions bot 進行：`data: YYYY-MM-DD 每日追蹤更新`、`data: YYYY-MM 月報選股`、`data: YYYY-MM 早鳥初篩`。
- 產出檔（`site/`、`reports/`、`index.html`）有衝突時，以 `python -m insider.build` 重建，不要手動合併。
- 不要提交任何憑證。

## 完成的定義（持續適用）
- 所有端點有真實回應 fixture 測試；`pytest` 全過。
- v2 迴歸：用 2026-12 原型資料重跑，82 檔各子項與 20 檔名單和 `expected.json` 一致。
- Excel 用 LibreOffice 重算 0 錯誤；HTML 在 1400／820／390 寬度無 console error、無橫向捲動。
- 修改規則或輸出時，同步更新 `docs/`、README、本檔，以及儀表板與 Excel 的「方法與說明」（`insider/build/method.py`）。
