"""資料抓取模組：twse（證交所）、openapi（TWSE OpenAPI）、mops（公開資訊觀測站）。

每個端點分成 fetch_*（取原始回應，經 Client 快取）與 parse_*（純函式，fixture 測試）。
"""
