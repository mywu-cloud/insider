# CLAUDE.md — 給 Claude Code 的交接說明

## 專案擁有者與慣例
- 擁有者：MY（台股投資人／分析師，高雄），全程使用**繁體中文**（程式註解、commit 訊息、輸出文字）。
- 台股色彩慣例：**紅＝上漲／買超／增加，綠＝下跌／賣超／減少**，橘＝風險警示。
- 本專案輸出一律**淺色背景**（MY 對本專案明確指定，覆蓋他一般偏好的深色）。
- 所有投資相關輸出都要附**免責聲明**（僅供研究參考，不構成投資建議）。
- 數字只能用實際抓到的資料；抓不到就寫「資料暫缺」，**絕不估計或捏造**。

## 先讀這些
1. `README.md` → 全貌
2. `docs/02-data-sources.md` → 端點都已實測，照抄參數即可，別重新猜
3. `docs/03-screening-scoring.md` → 評分規則（數字公式要和 Excel 公式一致）
4. `docs/09-data-model.md` → 檔案 schema
5. `reference/prototype_2026-12-17/` → 第一期的 Python 原型（資料是手動貼入的文字檔），**邏輯可直接移植**；`reference/sample_outputs/` 是 MY 已看過、認可的 HTML／Excel 樣式

## 建議實作順序
1. **骨架**：`insider/`（Python package）、`requirements.txt`（requests、pandas、openpyxl、beautifulsoup4、lxml）、共用 HTTP client（重試、節流、WAF 偵測）。
2. **資料抓取模組**（`insider/sources/`）：`twse.py`（MI_INDEX、T86、BWIBBU、TWT49U）、`openapi.py`（t187ap11_L、t187ap05_L、t187ap14_L、t187ap03_L）、`mops.py`（stapap1、t56sb12 日報表）。每個都要有離線測試（存一份真實回應到 `tests/fixtures/`）。
3. **每日追蹤**（`insider/daily.py`）＋ `daily.yml` → 最先上線，因為第一期 20 檔已經在等追蹤（基準日 2026-12-17）。先**回補 12/18 起的資料**。
4. **月報選股**（`insider/monthly.py`）：先移植原型的「全體合計」版本，產出要與 `reference/sample_outputs` 的 2026-12 名單一致（作為迴歸測試），再加上逐人分析。
5. **早鳥初篩**（`insider/early.py`）。
6. **回測**（`insider/backtest.py`）。
7. **輸出**（`insider/build/`）：HTML 儀表板（`site/index.html`）與 Excel（`reports/`）。

## 重要陷阱（2026-12 實測）
- **公開資訊觀測站 WAF**：並行查詢或間隔太短會被擋，回應頁含「因為安全性考量」。**只能單執行緒**，stapap1 間隔 ≥1.3 秒、t56sb12 間隔 ≥2.5 秒；被擋時暫停 10 分鐘（stapap1）／90 秒（t56sb12）。
- **GitHub Actions 的 IP 在海外**：證交所／觀測站是否會擋境外 IP **尚未驗證**。第一個 PR 就要用 `workflow_dispatch` 實測每個端點；若被擋，改用 self-hosted runner（MY 的 Mac）或維持 Claude 排程＋MY 的 Chrome 方案，並在 `docs/08-schedule-ops.md` 記錄結果。
- **董監持股率可能 >100%**：法人董事多席重複揭露（同一法人在「董事長本人」與「董事本人」各列一次）。計算水位時以「人名去重」後再加總，顯示時若仍 >100% 標「重複揭露」。
- **「增加」多數不是市場買進**：配股、現增、私募、改選、員工認股都會讓持股增加，必須依 `docs/03` 的來源分類處理。
- **openapi.twse.com.tw 只提供最新月**；歷史月份要用觀測站 stapap1。
- **申報轉讓是「預定」**，不代表已成交；實際成交要看隔月月報。

## Git 規範
- 預設分支 `main`；功能開分支 `feat/xxx`，PR 合併。
- 資料 commit 由 Actions bot 進行，訊息格式：`data: YYYY-MM-DD 每日追蹤更新`、`data: YYYY-MM 月報選股`。
- 不要提交任何憑證；需要的 token 放 GitHub Secrets。

## 完成的定義
- 所有端點有 fixture 測試；`pytest` 全過。
- `daily.yml` 連續 5 個交易日成功並 commit 資料。
- 用 2026-12 的資料重跑 `monthly`，名單與 `data/picks/2026-12.json` 一致（逐人分析上線前的版本）。
- Excel 用 LibreOffice 重算 0 錯誤；HTML 無 console error、無橫向捲動。
