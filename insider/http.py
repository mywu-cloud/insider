"""共用 HTTP client：重試（指數退避）、每個主機的最小間隔、觀測站 WAF 偵測、原始回應快取。

離線／備援模式：設定 raw_dir 後，所有請求先找 raw_dir/<key>，存在就直接讀檔、不連網。
這讓「Claude 排程＋MY 的 Chrome 抓原始資料 → commit 進 repo → Actions 只算」的方案 B
與測試都能共用同一套程式。
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import requests

log = logging.getLogger("insider.http")

WAF_MARK = "因為安全性考量"
UA = "Mozilla/5.0 (insider research bot; +https://github.com/mywu-cloud/insider)"

# 每個主機的最小請求間隔（秒）與被 WAF 擋時的暫停秒數（docs/02 實測值）
HOST_RULES = {
    "www.twse.com.tw": {"interval": 1.5, "waf_pause": 0},
    "openapi.twse.com.tw": {"interval": 0.5, "waf_pause": 0},
    "mops.twse.com.tw": {"interval": 1.3, "waf_pause": 600},
    "mopsov.twse.com.tw": {"interval": 2.5, "waf_pause": 90},
}


class FetchError(RuntimeError):
    pass


class WafBlocked(FetchError):
    pass


@dataclass
class Client:
    raw_dir: Path | None = None      # 離線讀取來源
    save_dir: Path | None = None     # 線上抓到後另存原始回應（除錯用）
    offline: bool = False            # True：只讀 raw_dir，不連網
    retries: int = 3
    timeout: int = 30
    sleep = staticmethod(time.sleep)
    _last: dict = field(default_factory=dict)
    stats: list = field(default_factory=list)

    def __post_init__(self):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = UA

    # ---- 快取 ----
    def _cached(self, key: str) -> str | None:
        if self.raw_dir and key:
            p = Path(self.raw_dir) / key
            if p.exists():
                return p.read_text(encoding="utf-8")
        return None

    def _save(self, key: str, text: str):
        if self.save_dir and key:
            p = Path(self.save_dir) / key
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")

    def _throttle(self, host: str):
        interval = HOST_RULES.get(host, {}).get("interval", 1.0)
        last = self._last.get(host)
        if last is not None:
            wait = interval - (time.monotonic() - last)
            if wait > 0:
                self.sleep(wait)
        self._last[host] = time.monotonic()

    # ---- 主要介面 ----
    def text(self, method: str, url: str, *, key: str, offline_only: bool = False, **kw) -> str:
        cached = self._cached(key)
        if cached is not None:
            self.stats.append({"key": key, "source": "raw", "ok": True})
            return cached
        if offline_only or self.offline:
            raise FetchError(f"離線模式找不到 {key}")
        host = urlparse(url).hostname or ""
        waf_pause = HOST_RULES.get(host, {}).get("waf_pause", 0)
        err: Exception | None = None
        waf_hits = 0
        timeout = kw.pop("timeout", None) or self.timeout
        for attempt in range(self.retries):
            self._throttle(host)
            t0 = time.monotonic()
            try:
                r = self.session.request(method, url, timeout=timeout, **kw)
                body = r.text
                if WAF_MARK in body:
                    waf_hits += 1
                    raise WafBlocked(f"{host} WAF 封鎖")
                r.raise_for_status()
                self.stats.append({"key": key, "source": "net", "ok": True, "status": r.status_code,
                                   "sec": round(time.monotonic() - t0, 2)})
                self._save(key, body)
                return body
            except WafBlocked as e:
                err = e
                if waf_hits >= 2:
                    break
                log.warning("%s；暫停 %s 秒", e, waf_pause)
                self.sleep(waf_pause)
            except requests.RequestException as e:
                err = e
                self.sleep(2 ** attempt)
        self.stats.append({"key": key, "source": "net", "ok": False, "error": str(err)})
        raise FetchError(f"{key} 抓取失敗：{err}") from err

    def json(self, method: str, url: str, *, key: str, **kw):
        return json.loads(self.text(method, url, key=key, **kw))
