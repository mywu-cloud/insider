"""規模級距（docs/03、config/tiers.yaml）。"""
from __future__ import annotations

from functools import lru_cache

import yaml

from ..util import ROOT


@lru_cache(maxsize=1)
def load(path: str | None = None) -> dict:
    return yaml.safe_load(open(path or ROOT / "config/tiers.yaml", encoding="utf-8"))


def tier(cap_yi: float, cfg: dict | None = None) -> dict:
    """實收資本額（億元）→ {'tier': 'S4 中大型', 'base': 4.0, 'lo': 8, 'hi': 35, 'rng': '8%～35%'}（百分比單位）。"""
    cfg = cfg or load()
    for t in cfg["tiers"]:
        if t["cap_max"] is None or cap_yi <= t["cap_max"]:
            base = t["base"]
            if t.get("base_le_3e8") is not None and cap_yi <= 3:
                base = t["base_le_3e8"]
            lo, hi = t["range"]
            pct = lambda x: round(x * 100, 4) if round(x * 100) != round(x * 100, 4) else int(round(x * 100))
            b = round(base * 100, 4)
            return {"tier": f"{t['id']} {t['name'].strip()}", "base": int(b) if b == int(b) else b,
                    "lo": pct(lo), "hi": pct(hi), "rng": f"{pct(lo)}%～{pct(hi)}%"}
    raise ValueError(cap_yi)
