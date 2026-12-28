"""共用小工具：民國年轉換、數字解析、路徑。"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TZ_TW = dt.timezone(dt.timedelta(hours=8))

STOCK_CODE_RE = re.compile(r"^[1-9]\d{3}$")


def parse_date(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def ymd(d: dt.date) -> str:
    """2026-12-18 → 20261218（證交所參數格式）"""
    return d.strftime("%Y%m%d")


def roc_year(d: dt.date) -> int:
    return d.year - 1911


def roc_to_date(s: str) -> dt.date | None:
    """'115/12/18' → date(2026,12,18)；無法解析回傳 None。"""
    m = re.match(r"^\s*(\d{2,3})/(\d{1,2})/(\d{1,2})\s*$", s or "")
    if not m:
        return None
    return dt.date(int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3)))


def num(s) -> float | None:
    """'1,234.5' → 1234.5；'--'、''、None、'X' 視為缺值。"""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = str(s).replace(",", "").replace("%", "").strip()
    if t in ("", "--", "---", "-", "X", "N/A"):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def to_int(s) -> int | None:
    v = num(s)
    return None if v is None else int(round(v))


def sign_from_html(s: str) -> int:
    """MI_INDEX 漲跌欄是 HTML 字串，例如 <p style= color:red>+</p>；平盤為空白或 ' '。"""
    t = re.sub(r"<[^>]+>", "", s or "").strip()
    if t.startswith("-"):
        return -1
    if t.startswith("+"):
        return 1
    return 0


def now_tw() -> dt.datetime:
    return dt.datetime.now(TZ_TW)


def data_day(now: dt.datetime | None = None) -> dt.date:
    """每日追蹤沒指定日期時要抓哪一天：台灣時間 15:00 前視為前一天。
    GitHub 排程常延遲數小時、跨過午夜才執行；直接用「今天」會抓到還沒開盤的日子而漏掉前一交易日。"""
    now = now or now_tw()
    return (now - dt.timedelta(days=1)).date() if now.hour < 15 else now.date()
