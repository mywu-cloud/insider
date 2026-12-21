"""v2 評分（docs/03；2026-12 第一期規則）。由原型 score2.py 移植，公式逐項一致（迴歸測試保證）。

輸入一家公司的 dict（欄位見 REQUIRED），回傳加上衍生欄位與分數的新 dict。
所有數字都來自輸入；缺值（None）依原型規則給 0 分，不估計。
"""
from __future__ import annotations

import math
from functools import lru_cache

import yaml

from ..util import ROOT
from .tiers import tier as tier_of

RULES_VERSION = "v2-2026-12-18"
PATTERNS = ("連續加碼", "單月加碼", "增減互見")

REQUIRED = ("code", "name", "close", "ch2m", "dd", "vol", "f2m", "i2m", "f10", "i10", "yld", "pe", "pb",
            "ind", "yoy", "cum", "eps", "opm", "sh", "hold", "tr")
# hold: [(self, pledged, dir), ...] 三個月（M0, Mm, M1），單位張
# tr:   {'m': 市場賣出張, 'nm': 非市場移轉張, 'det': 明細文字}
# sh:   已發行股數（張）；cap_yi 可另給（實收資本額，億元），未給時以 sh×面額 10 元換算（原型作法）


@lru_cache(maxsize=1)
def load_cfg(path: str | None = None) -> dict:
    return yaml.safe_load(open(path or ROOT / "config/scoring.yaml", encoding="utf-8"))


def clip(x, a, b):
    return max(a, min(b, x))


def R1(x):
    return round(x, 1)


def pattern_of(a: float, b: float) -> str:
    """兩段增減 → 型態（與原型相同的判斷式，含 0 的邊界）。"""
    if a > 0 and b > 0:
        return "連續加碼"
    if (a > 0) != (b > 0) and (a >= 0 and b >= 0):
        return "單月加碼"
    if a * b < 0:
        return "增減互見"
    return "單月加碼"


def level_score(dir_pct: float, self_pct: float, base: float, lo: float) -> tuple[float, str]:
    if dir_pct >= lo:
        return 5, "合理區間內或以上"
    if dir_pct >= base:
        return 2.5, "高於法定成數、低於合理區間"
    if self_pct >= base:
        return 2.5, "董事本人持股偏低，主要由大股東持有"
    return 0, "低於法定成數"


def score_v2(inp: dict, cfg: dict | None = None) -> dict:
    cfg = cfg or load_cfg()
    pen_cfg = cfg["penalty"]
    r = dict(inp)
    (s0, p0, d0), (s1, p1, d1), (s2, p2, d2) = r.pop("hold")
    r["h"] = [s0, s1, s2]
    r["plr"] = [round(p / s * 100, 1) if s else 0 for s, p in ((s0, p0), (s1, p1), (s2, p2))]
    r["dir_lots"] = d2
    cap = r.get("cap_yi") or r["sh"] * 10000 / 1e8
    r["cap_yi"] = round(cap, 1)
    t = tier_of(cap)
    base, lo = t["base"], t["lo"]
    r.update(tier=t["tier"], base=base, rng=t["rng"])
    d = s2 - s0
    r["d_lots"] = d
    r["d_pct_sh"] = d / r["sh"] * 100
    r["d_pct_hold"] = d / s0 * 100 if s0 else 0
    r["eq_pct"] = r["d_pct_sh"] * 15 / base
    r["pattern"] = pattern_of(s1 - s0, s2 - s1)
    r["dir_pct"] = d2 / r["sh"] * 100
    r["self_pct"] = s2 / r["sh"] * 100
    s_lvl, r["lvtxt"] = level_score(r["dir_pct"], r["self_pct"], base, lo)
    tr = r.pop("tr", None) or {"m": 0, "nm": 0, "det": ""}
    r["tr_m"], r["tr_nm"], r["tr_det"] = tr["m"], tr["nm"], tr["det"]

    w = cfg["versions"][RULES_VERSION]["insider"]
    s_int = clip(math.log10(1 + r["eq_pct"] * 100) / math.log10(301) * w["intensity"], 0, w["intensity"])
    s_con = {"連續加碼": w["continuity"], "單月加碼": w["continuity"] / 2, "增減互見": 0}[r["pattern"]]
    s_lots = clip(math.log10(1 + max(d, 0)) / math.log10(20001) * w["lots"], 0, w["lots"])

    dd_cfg = cfg["common"]["drawdown"]
    s_dd = clip((-r["dd"] - dd_cfg["start"]) / dd_cfg["span"] * dd_cfg["max"], 0, dd_cfg["max"])

    fc = cfg["common"]["fundamental"]
    s_f = 0
    if r["cum"] is not None:
        s_f += clip((r["cum"] + 10) / 60 * fc["cum"], 0, fc["cum"])
    if r["yoy"] is not None:
        s_f += clip((r["yoy"] + 10) / 60 * fc["yoy"], 0, fc["yoy"])
    if r["eps"] and r["eps"] > 0:
        s_f += fc["eps_pos"]
    if r["opm"] is not None and r["opm"] > 5:
        s_f += clip(r["opm"] / 20 * fc["opm"], 0, fc["opm"])
    elif r["opm"] is None and r["eps"] and r["eps"] > 0:
        s_f += fc["fin_no_opm"]

    vc = cfg["common"]["valuation"]
    s_v = 0
    if r["pe"] and r["pe"] > 0:
        s_v += clip((30 - r["pe"]) / 25 * vc["pe"], 0, vc["pe"])
    if r["pb"]:
        s_v += clip((4 - r["pb"]) / 3.4 * vc["pb"], 0, vc["pb"])
    if r["yld"]:
        s_v += clip(r["yld"] / 6 * vc["yield"], 0, vc["yield"])

    ic = cfg["common"]["institution"]
    s_i = ((ic["net10"] if r["f10"] + r["i10"] > 0 else 0)
           + (ic["net_window"] if r["f2m"] + r["i2m"] > 0 else 0)
           + (ic["trust_any"] if r["i10"] > 0 or r["i2m"] > 0 else 0))

    pen = {}
    if r["plr"][2] > 30:
        pen["質押>30%"] = pen_cfg["pledge_over_30"]
    if r["plr"][2] - r["plr"][0] >= 5:
        pen["設質比例上升≥5pt"] = pen_cfg["pledge_up_5pt"]
    big = r["tr_m"] >= 0.5 * max(d, 1) or r["tr_m"] >= 0.005 * r["sh"]
    if r["tr_m"] > 0:
        pen["市場賣出申報"] = pen_cfg["market_sale_big"] if big else pen_cfg["market_sale_small"]
    r["sell_flag"] = "內部人逢高調節" if r["tr_m"] > 0 and big else ("有市場賣出申報" if r["tr_m"] > 0 else "")
    if r["eps"] is not None and r["eps"] <= 0:
        pen["EPS≤0"] = pen_cfg["eps_nonpos"]
    sm = pen_cfg["small_increase"]
    thr = sm["lots_s6_s7"] if r["tier"].startswith(("S6", "S7")) else sm["lots_default"]
    if d < thr:
        pen[f"增持<{thr}張"] = sm["pts"]

    r["s"] = dict(int=R1(s_int), con=s_con, lots=R1(s_lots), lvl=s_lvl, dd=R1(s_dd), fund=R1(s_f), val=R1(s_v), inst=s_i)
    r["s"]["ins"] = R1(r["s"]["int"] + s_con + r["s"]["lots"] + s_lvl)
    r["pen"] = pen
    r["pen_total"] = sum(pen.values())
    r["score"] = R1(r["s"]["int"] + s_con + r["s"]["lots"] + s_lvl + r["s"]["dd"] + r["s"]["fund"]
                    + r["s"]["val"] + s_i - r["pen_total"])
    return r


def auto_exclude(r: dict, cfg: dict | None = None) -> str:
    """人工剔除規則（docs/03）。回傳原因字串；不剔除回傳空字串。"""
    cfg = cfg or load_cfg()
    me = cfg.get("manual_exclude", {})
    if r.get("pe") and r["pe"] > me.get("pe_over", 1e9):
        return f"本益比 {r['pe']:.0f} 倍，估值失真（人工剔除）"
    if me.get("negative_opm_positive_eps") and r.get("opm") is not None and r["opm"] < 0 and (r.get("eps") or 0) > 0:
        return f"營益率 {r['opm']:.1f}% 為負但 EPS 為正，疑一次性收益（人工剔除）"
    if r["plr"][2] - r["plr"][0] >= 5 and r.get("sell_flag") == "內部人逢高調節":
        return "設質大增且同時有大量市場賣出申報（人工剔除）"
    return ""


RULES_V3 = "v3-person"


def score_v3(inp: dict, pa: dict, cfg: dict | None = None) -> dict:
    """v3：內部人面向改用逐人分析（docs/03 ① 內部人 30＝強度 12＋連續 4＋誰買群聚 6＋例行 3＋水位 5）。
    其他四面向沿用 v2；扣分改用調整後淨增持，並加「董事長市場賣出」「CI 占比 >50%」。
    pa：person.analyze() 的結果。v2 欄位保留在 r['v2'] 供對照。"""
    cfg = cfg or load_cfg()
    w = cfg["versions"][RULES_V3]["insider"]
    pen_cfg = cfg["penalty"]
    r = score_v2(inp, cfg)
    r["v2"] = {"score": r["score"], "s": dict(r["s"]), "pen": dict(r["pen"]), "pattern": r["pattern"], "d_lots": r["d_lots"]}
    d = pa["adj_lots"]
    base, sh = r["base"], r["sh"]
    r["adj_lots"] = d
    r["eq_pct_adj"] = d / sh * 100 * 15 / base if d > 0 else 0.0
    r["pattern"] = pattern_of(*pa["adj_seg"])
    r["person"] = pa
    s_int = clip(math.log10(1 + r["eq_pct_adj"] * 100) / math.log10(301) * w["intensity"], 0, w["intensity"])
    s_con = {"連續加碼": w["continuity"], "單月加碼": w["continuity"] / 2, "增減互見": 0}[r["pattern"]]
    n = pa["cluster_n"]
    s_who = min(3, max(0.0, pa["weighted_share"]) * 3) + (3 if n >= 3 else n)
    s_who = min(s_who, w["who_cluster"])
    s_rt = w["routine"] / 2 if pa["opp_share"] is None else pa["opp_share"] * w["routine"]
    s_lvl = r["s"]["lvl"]
    pen = {k: v for k, v in r["pen"].items() if not k.startswith(("市場賣出", "增持<"))}
    big = r["tr_m"] >= 0.5 * max(d, 1) or r["tr_m"] >= 0.005 * sh
    if r["tr_m"] > 0:
        pen["市場賣出申報"] = pen_cfg["market_sale_big"] if big else pen_cfg["market_sale_small"]
    r["sell_flag"] = "內部人逢高調節" if r["tr_m"] > 0 and big else ("有市場賣出申報" if r["tr_m"] > 0 else "")
    if inp.get("tr", {}).get("chair_m", 0) > 0:
        pen["董事長市場賣出"] = pen_cfg["chair_market_sale"]
    sm = pen_cfg["small_increase"]
    thr = sm["lots_s6_s7"] if r["tier"].startswith(("S6", "S7")) else sm["lots_default"]
    if d < thr:
        pen[f"調整後增持<{thr}張"] = sm["pts"]
    if pa["ci_share"] > 0.5:
        pen["現增私募占比>50%"] = pen_cfg["ci_share_over_50"]
    s = r["s"]
    if cfg["versions"][RULES_V3].get("drawdown_rank") and inp.get("dd_pct") is not None:
        # 跌深：回落幅度勝過流動性合格股票的百分位 ×15（多頭月放寬門檻時仍有鑑別度）
        s["dd"] = R1(clip(inp["dd_pct"] / 100 * cfg["common"]["drawdown"]["max"], 0, cfg["common"]["drawdown"]["max"]))
    s.update(int=R1(s_int), con=s_con, who=R1(s_who), rt=R1(s_rt), lvl=s_lvl)
    s.pop("lots", None)
    s["ins"] = R1(s["int"] + s_con + s["who"] + s["rt"] + s_lvl)
    r["pen"], r["pen_total"] = pen, sum(pen.values())
    r["score"] = R1(s["ins"] + s["dd"] + s["fund"] + s["val"] + s["inst"] - r["pen_total"])
    r["rules_version"] = RULES_V3
    return r
