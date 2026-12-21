# insider｜台股「跌深＋內部人加碼」篩選與追蹤系統

每月從上市股中找出「近 2 個月跌深、但董監事／經理人／10% 以上大股東持股增加」的股票，依規模級距、加碼連續性、增加來源、設質與申報轉讓等條件評分選出 20 檔，並在入選後每日追蹤收盤、法人買賣與報酬，累積成回測統計，用來驗證哪些條件真的有效。

> 本專案只做資料整理與量化篩選，供研究參考，不構成投資建議。所有輸出都必須附上免責聲明。

---

## 現況（2026-12-21 交接）

| 項目 | 狀態 |
|---|---|
| 規則與規格 | ✅ 已完成，見 `docs/` |
| 原型（手動資料版） | ✅ 2026-12-17 已用 Python 原型跑出第一期 20 檔，程式與輸出在 `reference/` |
| 第一期名單 | ✅ `data/picks/2026-12.json`、`data/picks/current.json` |
| 自動化程式（本 repo 主體） | 🟡 每日追蹤、月報選股（v2，12 月名單逐項重現）、早鳥初篩、回測統計、HTML／Excel 輸出已完成；**逐人分析（v3）待做** |
| 每日追蹤資料 | 🟡 已回補 2026-12-18（用 MY 的 Chrome 抓的真實回應離線計算） |
| GitHub Actions workflow | 🟡 `daily.yml`、`early.yml`、`monthly.yml`、`probe.yml` 已寫好；2026-12-21 probe 實測：GitHub 境外 IP 可直連全部端點 |
| 輸出 | ✅ `site/index.html`（淺色儀表板，新增每日追蹤、回測統計分頁）、`reports/台股跌深內部人加碼精選20檔_YYYY-MM.xlsx`（LibreOffice 重算 0 錯誤） |
| 每月 16 日 Claude 排程（雲端摘要與 Drive 交付） | 🟡 已存在，用 MY 的 Chrome 抓資料；本 repo 上線後改為讀取本 repo 的資料 |

## 三大功能（MY 2026-12-21 確認三項都要做）

1. **每日追蹤＋回測**（`docs/04-daily-tracking.md`、`docs/06-backtest.md`）
   每個交易日抓入選股的收盤、漲跌、漲跌幅、成交量、外資／投信買賣超，計算入選後累積報酬、超額報酬、停損警示；每檔追蹤 60 個交易日後結案，累積 5／20／60 日報酬統計。
2. **10 日早鳥初篩**（`docs/05-early-bird.md`）
   每月 10 日只查跌深池中「已申報當月內部人持股」的公司，產出預覽名單；16 日完整月報再定案。
3. **逐人分析月報**（`docs/03-screening-scoring.md`）
   從「看全體內部人合計」升級為「看每一個人」：增加來源分類（配股、現增、私募、改選、員工認股 vs 市場買進）、誰在買（職稱權重）、群聚、例行 vs 機會性、相對本人持股的加碼強度、逆勢程度。

## 文件索引

| 檔案 | 內容 |
|---|---|
| `CLAUDE.md` | 給 Claude Code 的工作規範與實作順序（**先讀這個**） |
| `docs/01-strategy.md` | 策略意義、實證依據、什麼樣的「增加」才算訊號 |
| `docs/02-data-sources.md` | 所有資料端點、參數、欄位位置、速率限制與已知陷阱（已實測） |
| `docs/03-screening-scoring.md` | 篩選流程、規模級距、逐人分析、評分與扣分規則 |
| `docs/04-daily-tracking.md` | 每日追蹤欄位、停損警示、檔案格式 |
| `docs/05-early-bird.md` | 10 日早鳥初篩 |
| `docs/06-backtest.md` | 回測統計與分組比較 |
| `docs/07-outputs.md` | HTML 儀表板、Excel、摘要的格式規範（台股紅漲綠跌、淺色背景） |
| `docs/08-schedule-ops.md` | 每月／每日時程、cron、與既有排程的串接、風險與備援 |
| `docs/09-data-model.md` | 資料夾結構與 JSON／CSV schema |

## 資料流（目標架構）

```
GitHub Actions（本 repo，台灣時間）
 ├─ daily.yml   交易日 16:40 ── 抓收盤/法人/事前轉讓日報 ─→ data/daily/*.csv、data/transfers/*.csv
 ├─ early.yml   每月 10 日     ── 跌深池 × 已申報公司      ─→ data/early/YYYY-MM.json
 └─ monthly.yml 每月 16 日     ── 完整月報＋逐人分析＋評分 ─→ data/picks/YYYY-MM.json、current.json
                                                            data/insider/YYYY-MM/*.json
 └─ build：產生 site/index.html（淺色互動儀表板）與 reports/*.xlsx

Claude 雲端排程（不需 MY 電腦）
 └─ 讀取本 repo 的 data/ 與 reports/ → 上傳 Google Drive「台股跌深內部人加碼月報」→ 推播摘要
```

## 快速開始（實作完成後）

```bash
pip install -r requirements.txt
python -m insider.daily   --date 2026-12-18      # 每日追蹤
python -m insider.early   --month 2026-12        # 早鳥初篩（查 115/11 月報）
python -m insider.monthly --month 2026-12        # 完整月報與選股
python -m insider.build                          # 產生 HTML 與 Excel
python -m insider.backtest                       # 回測統計（每日追蹤後會自動跑）
python -m insider.probe                          # 端點探測（驗證境外 IP）
pytest -q                                        # 112 項測試
```

## 授權與聲明

資料來源為臺灣證券交易所、TWSE OpenAPI、公開資訊觀測站的公開資訊。本專案僅供研究參考，不構成投資建議；內部人增持不代表股價必然上漲，請自行查證並控管風險。
