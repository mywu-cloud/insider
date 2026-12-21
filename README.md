# insider｜台股「董監事等內部人加碼」篩選與追蹤系統

> 2026-12-21 起網站與 Excel 名稱改為「董監事等內部人加碼」（MY：「跌深」只是近兩個月市場回檔的結果，不宜當名稱）；篩選條件不變。

每月從**上市**與**上櫃**股票中，分別找出「近 2 個月跌深、但董監事／經理人／10% 以上大股東持股增加」的股票。逐人分析每一筆持股增加的來源（市場買進、配股、現增、私募、新任董事、員工認股），再依規模級距、加碼連續性、誰在買、設質與申報轉讓等條件評分：**上市選 20 檔、上櫃選 10 檔**。入選後每日追蹤收盤、法人買賣與報酬，累積成回測統計，用來驗證哪些條件真的有效。

- 網站：<https://in-sider.pages.dev>（上市、上櫃分頁切換，提供 CSV／Excel 下載）
- 本專案只做資料整理與量化篩選，供研究參考，**不構成投資建議**。所有輸出都必須附上免責聲明。

---

## 現況（2026-12-21）

| 項目 | 狀態 |
|---|---|
| 每日追蹤＋回測 | ✅ 上線。第一期（上市 2026-12，v2 規則）20 檔自 2026-12-18 起追蹤 |
| 月報選股 | ✅ v2 以原型資料逐項重現 12 月名單；**2027-01 起正式改用 v3（逐人分析）**，v2 同檔數名單另存對照 |
| 逐人分析 v3 | ✅ 增加來源分類、誰在買、群聚、例行性；已用永豐金現增、東森配股＋現增、麗臺私募、宏正新任董事等真實案例驗證 |
| 10 日早鳥初篩 | ✅ 上線（2027-01-10 首次） |
| 上櫃 | ✅ 2026-12-21 納入，與上市**分開**選股、追蹤、回測與網頁；2027-01 起每月產出 |
| 網站與下載 | ✅ in-sider.pages.dev（Cloudflare Pages，repo 根目錄為輸出；`index.html` 導向 `site/`） |
| GitHub Actions | ✅ `daily.yml`（交易日 16:40）、`early.yml`（10 日 16:50）、`monthly.yml`（16 日 16:25）；境外 IP 實測可直連證交所、櫃買中心、觀測站 |
| 補跑排程 | ✅ MY 的 Claude 排程「7 站資料更新觸發」20:43／21:17 會觸發 `daily.yml`（當日已有資料自動跳過） |
| 舊的每月 16 日 Chrome 排程 | 🟡 仍開著；2027-02-17 會提醒 MY 決定改為讀本 repo 結果或停用 |
| 逆勢程度（docs/03 第 7 點） | ⬜ 待每日行情累積後實作 |

## 上市與上櫃的篩選條件

| | 上市 | 上櫃 |
|---|---|---|
| 回落 | 自區間最高價回落 ≥18%；候選 <30 檔時放寬到 12%、8%（階梯式，2026-12-22） | 同左；候選 <15 檔時放寬 |
| 流動性 | 區間日均成交量 ≥1,000 張 | 區間日均成交金額 ≥3,000 萬元，且日均量 ≥100 張 |
| 候選 | 董監事、經理人、10% 大股東本人持股 M1 > M0 | 同左 |
| 入選檔數 | 20 | 10 |
| 比較基準 | 加權指數 | 櫃買指數 |

上櫃以成交金額為主要流動性門檻：同樣張數在不同股價下流動性差很多（2026-12 試算：≥500 張會留下日均只成交 373 萬元的低價股、刪掉日均 2 億元以上的高價股）；張數下限只用來排除成交極少的股票。設定在 `config/scoring.yaml` 的 `screen`、`screen_otc`。

## 三大功能

1. **每日追蹤＋回測**（`docs/04`、`docs/06`）：每個交易日記錄收盤、法人、累積報酬與超額報酬、停損警示；60 個交易日後結案，累積 5／20／60 日統計。上市、上櫃分開統計。
2. **10 日早鳥初篩**（`docs/05`）：每月 10 日只查已申報上月持股的公司，產出預覽名單；16 日月報自動列出預覽與正式名單差異。
3. **逐人分析月報**（`docs/03`）：增加來源分類、誰在買（職稱權重）、群聚、例行 vs 機會性、相對本人持股的加碼強度。

## 文件索引

| 檔案 | 內容 |
|---|---|
| `CLAUDE.md` | 給 Claude Code 的工作規範、已做的決定、陷阱（**先讀這個**） |
| `docs/01-strategy.md` | 策略意義、實證依據 |
| `docs/02-data-sources.md` | 所有資料端點（證交所、櫃買中心、觀測站）、參數、欄位、速率限制（已實測） |
| `docs/03-screening-scoring.md` | 篩選流程、規模級距、逐人分析、評分與扣分、上櫃條件 |
| `docs/04-daily-tracking.md` | 每日追蹤欄位、停損警示 |
| `docs/05-early-bird.md` | 10 日早鳥初篩 |
| `docs/06-backtest.md` | 回測統計、分組比較、v2 對照名單 |
| `docs/07-outputs.md` | HTML 儀表板、Excel、下載的格式規範 |
| `docs/08-schedule-ops.md` | 時程、cron、補跑排程、境外 IP 實測紀錄 |
| `docs/09-data-model.md` | 資料夾結構與 schema |

## 資料流

```
GitHub Actions（台灣時間）
 ├─ daily.yml   交易日 16:40 ─ 上市＋上櫃收盤／法人／指數、事前轉讓日報（SY＋OY）
 │                             → data/daily/*.csv、data/transfers/*.csv、data/backtest/trades.csv、reports/backtest_summary*.json
 ├─ early.yml   每月 10 日    ─ 上市、上櫃各自的預覽名單 → data/early/YYYY-MM[-otc].json
 ├─ monthly.yml 每月 16 日    ─ 上市、上櫃依序：跌深池 → 候選池 → 逐人分析 → 評分 → 選股
 │                             → data/picks/YYYY-MM[-otc].json、current[-otc].json、data/shadow/、data/monthly/、data/insider/、data/events/
 └─ build                     → site/index.html（上市）、site/otc/index.html（上櫃）、各自 downloads/；reports/*.xlsx
Cloudflare Pages：push 後自動部署 in-sider.pages.dev
```

## 指令

```bash
pip install -r requirements.txt
python -m insider.daily   --date 2026-12-18               # 每日追蹤（上市＋上櫃）
python -m insider.early   --date 2027-01-10 --market all   # 早鳥初篩（L／O／all）
python -m insider.monthly --date 2027-01-16 --market all   # 月報選股（L／O／all）
python -m insider.build                                     # 儀表板與 Excel（有哪個市場的名單就產生哪個）
python -m insider.backtest                                  # 回測統計
python -m insider.backfill --cohort 2026-12 --months 12     # 回補董監逐人持股（上櫃加 --market O）
python -m insider.probe                                     # 上市端點探測
pytest -q                                                   # 測試
```

## 授權與聲明

資料來源為臺灣證券交易所、證券櫃檯買賣中心、TWSE／TPEx OpenAPI、公開資訊觀測站的公開資訊。本專案僅供研究參考，不構成投資建議；內部人增持不代表股價必然上漲，請自行查證並控管風險。
