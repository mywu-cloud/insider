# 02｜資料來源（2026-12 已實測）

> 所有端點在 2026-12-17～18 以瀏覽器 fetch 實測可用；2026-12-21 以 GitHub Actions（境外 IP）實測亦全部可用（`docs/08`）。
> OpenAPI 實測欄名：t187ap11_L 的「選任時持股 」**帶尾端空白**；比例欄為「0.00%」字串；t187ap03_L 的「實收資本額」含特別股（台泥 772.3 億，普通股 752.3 億）。
> 共通：民國年＝西元−1911；數字欄位含千分位逗號需先移除；`--` 或空字串視為缺值。

## A. 臺灣證券交易所 www.twse.com.tw

### A1. 每日收盤行情 MI_INDEX
`GET /rwd/zh/afterTrading/MI_INDEX?date=YYYYMMDD&type=ALLBUT0999&response=json`
- 回傳 `tables[]`，取 `fields` 含「收盤價」且 `data` 筆數 >500 的 table。
- 欄位：證券代號(0)、證券名稱(1)、成交股數(2)、成交筆數(3)、成交金額(4)、開盤價(5)、最高價(6)、最低價(7)、收盤價(8)、漲跌(+/-)(9，HTML 字串含 `+`/`-`)、漲跌價差(10)、…、本益比(15)。
- 漲跌＝第 9 欄符號 × 第 10 欄；成交量（張）＝成交股數/1000。
- 非交易日回傳 `stat != "OK"` 或無 table。
- 普通股篩選：代號 `^[1-9]\d{3}$`。
- 另一張 table 含加權指數收盤（`fields` 含「指數」），每日追蹤要記錄加權指數作為基準。

### A2. 三大法人買賣超 T86
`GET /rwd/zh/fund/T86?date=YYYYMMDD&selectType=ALLBUT0999&response=json`
- 外資：`fields` 中含「外陸資買賣超股數(不含外資自營商)」的欄位；投信：以「投信買賣超」開頭的欄位。單位為股，存檔時轉張（/1000，四捨五入）。
- 間隔 1.5 秒。

### A3. 本益比／殖利率／淨值比 BWIBBU_d
`GET /rwd/zh/afterTrading/BWIBBU_d?date=YYYYMMDD&selectType=ALL&response=json`
- 欄位：證券代號(0)、名稱(1)、收盤價(2)、殖利率%(3)、股利年度(4)、本益比(5)、股價淨值比(6)、財報年/季(7)。

### A4. 除權除息計算結果表 TWT49U（增加來源分類用，**待實測**）
`GET /rwd/zh/exRight/TWT49U?startDate=YYYYMMDD&endDate=YYYYMMDD&response=json`
- 用來找出比較期間內有「除權」（配股）的公司與配股率，從內部人增加中扣除機械性增加。

## B. TWSE OpenAPI openapi.twse.com.tw（只提供最新期）
> 瀏覽器跨網域會被 CORS 擋；伺服器端（Actions）直接 GET 即可。

| 端點 | 內容 | 重點欄位 |
|---|---|---|
| `/v1/opendata/t187ap11_L` | 董監事持股餘額明細（**只有最新月**） | 公司代號、資料年月(如 11511)、職稱、姓名、選任時持股、目前持股、設質股數、設質股數佔持股比例、內部人關係人目前持股合計 |
| `/v1/opendata/t187ap05_L` | 月營收 | 資料年月、營業收入-當月營收、營業收入-去年同月增減(%)、累計營業收入-前期比較增減(%)、產業別 |
| `/v1/opendata/t187ap14_L` | 每股盈餘（季累計） | 年度、季別、基本每股盈餘(元)、營業收入、營業利益 |
| `/v1/opendata/t187ap03_L` | 公司基本資料 | 已發行普通股數或TDR原股發行股數、實收資本額、普通股每股面額 |
| `/v1/opendata/t187ap12_L` | 內部人事前申報（**只有近幾日**） | 僅供交叉檢查，歷史請用 C2 |

職稱值域（實測）：董事長本人、董事長之法人代表人、董事本人、董事之法人代表人、獨立董事本人、總經理本人、副總經理本人、經理本人、協理本人、副理本人、財務部門主管本人、會計部門主管本人、其他、大股東本人、副董事長本人、副董事長之法人代表人、常務董事本人、常務董事之法人代表人、大股東之法人代表人。

## C. 公開資訊觀測站

### C1. 董事監察人持股餘額（歷史月份）— 新版 API
`POST https://mops.twse.com.tw/mops/api/stapap1`
`Content-Type: application/json`
```json
{"companyId":"2330","dataType":"2","year":"115","month":"11"}
```
- `month` **不補零**；`dataType` 必須是 `"2"`（指定年月），`"1"` 會回 500。
- 回傳 `result.parentCompany.data`：每列 `[職稱, 姓名, 選任時持股, 目前持股, 設質股數, 設質股數佔持股比例(含%), 內部人關係人目前持股合計, 關係人設質股數, 關係人設質比例]`（2026-12-21 依 `titles` 欄校正；後三欄屬「配偶、未成年子女及利用他人名義持有部份」）；`result.parentCompany.total.allDirectorSupervisor` 等為合計。
- 驗證：2026-12 用 1101 台泥 115/09 回傳本人合計 924,331,361 股，與舊站一致；115/11 與 openapi 一致。
- **速率**：單執行緒、間隔 ≥1.3 秒。2026-12 一次查 82 檔×3 個月（246 次）無錯誤。
- 舊站 `mopsov.twse.com.tw/mops/web/ajax_stapap1`（form POST）也可用，但 2026-12-17 三路並行後被 WAF 封鎖約 1 小時，**不要並行**。

### C2. 上市公司持股轉讓日報表（事前申報，全市場、按日）
`POST https://mopsov.twse.com.tw/mops/web/ajax_t56sb12`
`Content-Type: application/x-www-form-urlencoded`
```
run=&step=2&year=115&month=12&day=16&report=SY&firstin=true
```
- `month`、`day` 補零兩位；`report=SY` 為上市（上櫃應為 `OY`，未實測）。
- 一次回傳**當日全部上市公司**的申報，HTML 表格；資料列為 18 欄：
  `c[0]異動情形, c[1]申報日期, c[2]公司代號, c[3]公司名稱, c[4]申報人身分, c[5]姓名, c[6]轉讓方式, c[7]轉讓股數, c[8]每日盤中最大得轉讓股數, c[9]受讓人, c[10]目前持有自有, c[11]目前持有信託, c[12]預定轉讓總股數自有, c[13]預定轉讓總股數信託, c[14]轉讓後自有, c[15]轉讓後信託, c[16]有效轉讓期間, c[17]是否申報持股未完成轉讓`
- 轉讓股數＝`c[12]+c[13]`；`c[0]` 含「撤」「取消」「更正」者排除。
- 轉讓方式值域（實測）：`一般交易(每日得轉讓股數限制)`、`盤後定價交易`、`鉅額逐筆交易`、`贈與`、`信託`、`洽特定人`，可能組合出現。
  - **市場賣出**：含「一般交易」「盤後定價」「鉅額」「逐筆」「拍賣」
  - **非市場移轉**：其餘（贈與、信託、洽特定人…）
- **速率**：單執行緒、間隔 ≥2.5 秒；2026-10-16～12-17 共 45 個平日、308 筆申報，無錯誤。被擋時暫停 90 秒。
- 背景：新版頁面 `mops.twse.com.tw/mops/#/web/t56sb12_q1` 會先呼叫 `/mops/api/redirectToOld` 取得加密網址再導向舊站的 autoForm，而 autoForm 實際 POST 的就是上面的 `ajax_t56sb12`，直接呼叫即可。

### C3. 內部人持股異動事後申報（實際成交，**待找端點**）
月報 C1 的月增減已能反映實際成交；若需逐筆，再從觀測站「內部人持股異動事後申報表」找端點。

### C4. 現金增資／私募／董監改選事件（增加來源分類用，**待找端點**）
- 優先用 C1 的「人名清單差異」判斷改選與代表人改派（不需額外資料）。
- 現增／私募：觀測站重大訊息全文檢索（關鍵字：現金增資、私募、定價、認股基準日），或「股權變動」相關彙總表。找到端點後補進本文件。


## E. 證券櫃檯買賣中心（上櫃，2026-12-21 以 GitHub Actions 實測）
> 新版網站 `www.tpex.org.tw/www/zh-tw/...` 為主；回應 `stat` 為小寫「ok」。程式：`insider/sources/tpex.py`，fixture：`tests/fixtures/tpex/`。

| 資料 | 端點 | 重點 |
|---|---|---|
| 每日收盤行情 | `GET /www/zh-tw/afterTrading/otc?date=YYYY/MM/DD&type=EW&response=json` | `tables[0]`「上櫃股票每日收盤行情(不含定價)」約 1,024 列；欄位：代號、名稱、收盤、漲跌（自帶 ±）、開盤、最高、最低、成交股數、成交金額(元)、成交筆數…、發行股數。舊版 `stk_quote_result.php` 會逾時、`dailyQ` 回 404 |
| 三大法人 | `GET /www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date=YYYY/MM/DD&response=json` | 24 欄：外資（不含外資自營商）買賣超＝第 4 欄、投信買賣超＝第 13 欄（股） |
| 本益比／殖利率／淨值比 | `GET /web/stock/aftertrading/peratio_analysis/pera_result.php?l=zh-tw&d=民國年/MM/DD&o=json` | 股票代號、公司名稱、本益比、每股股利、股利年度、殖利率(%)、股價淨值比。新版 `peQryDate` 會逾時 |
| 櫃買指數 | `GET /www/zh-tw/indexInfo/inx?date=YYYY/MM/DD&response=json` | 回傳整月：日期、開市、最高、最低、收市、漲/跌 |
| 除權除息計算結果 | `GET /www/zh-tw/bulletin/exDailyQ?startDate=YYYY/MM/DD&endDate=YYYY/MM/DD&response=json` | 有 **每仟股無償配股**、**現金增資股數**、**現金增資認購價**、**按持股比例仟股認購** → 配股／現增可直接判斷 |
| OpenAPI（最新期） | `/openapi/v1/mopsfin_t187ap11_O`（董監持股，中文欄名同上市）、`mopsfin_t187ap05_O`（月營收）、`mopsfin_t187ap14_O`（EPS：`Year`、`季別`、`SecuritiesCompanyCode`、`基本每股盈餘`、`營業收入`、`營業利益`）、`mopsfin_t187ap03_O`（`IssueShares`、`Paidin.Capital.NTDollars`） | 只有最新期 |
| 董監事持股（歷史） | 觀測站 stapap1（同 C1，上櫃公司代號可直接查） | 實測 5483 中美晶 115/11 正常 |
| 持股轉讓日報 | 觀測站 ajax_t56sb12，`report=OY` | 資料列 **17 欄**（無「是否申報持股未完成轉讓」），前 17 欄與上市相同；`OT`、`OTC`、`OR` 回「無持股未轉讓之情形」 |
## D. 已知陷阱
1. 觀測站 WAF：見上。被擋頁面關鍵字「因為安全性考量」。
2. 董監持股率 >100%：法人在多個職稱重複出現。逐人分析時以（姓名）去重再加總。
3. openapi 只有最新期；歷史月一律用 C1。
4. MI_INDEX 遇非交易日或無資料時往前一日再抓（2026-12 實測時 10/23 無資料，改用 10/22）。
5. KY 公司、TDR 的面額可能不是 10 元，實收資本額請用 t187ap03_L 的「實收資本額」欄，不要用股數×10。
