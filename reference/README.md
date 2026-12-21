# reference/（唯讀）

2026-12-17～18 由 Claude 在對話中產出的原型，供移植邏輯與迴歸測試用。

- `prototype_2026-12-17/`
  - `score2.py`：v2 評分（讀 fund.txt、hold.txt、px2.txt、tr.json）
  - `build3.py`：選 20 檔、產生理由文字與上期比較
  - `make_html2.py`、`make_xlsx2.py`：HTML／Excel 產生器（樣式基準）
  - `fund.txt`：代號,產業,當月營收YoY,累計YoY,EPS,營益率,股數(張)
  - `hold.txt`：代號, 9月 self:設質:dir, 10月…, 11月…（單位：張）
  - `px2.txt`：代號|名稱|收盤|2月漲跌%|回落%|日均量|外資2月|投信2月|外資10日|投信10日|殖利率|本益比|PB|週收盤
  - `tr.json`：區間內申報轉讓（市場賣出／非市場移轉張數與明細）
- `sample_outputs/`：MY 已確認的樣式

原型的資料是從瀏覽器手動抓取後貼成文字檔，正式程式請改用 `docs/02` 的端點自動抓取。
