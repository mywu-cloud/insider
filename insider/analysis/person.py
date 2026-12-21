"""逐人分析（docs/03「逐人分析」）。

輸入：同一公司依時間排序的月報逐人列（data/insider/YYYY-MM/CODE.json 的 rows，單位股），
      至少 [M0, Mm, M1]，可再往前帶 M−3 與 12 個月歷史；配股率與現增／私募事件。
輸出：調整後淨增持、增加來源拆解、買進者、群聚、例行性、加碼強度。

增加來源判斷順序（先符合先歸類）：
  NEW 新任／改派（不計）→ EXIT 解任（不計）→ XR 配股（扣除前月持股×配股率）→
  CI 現增／私募（事件表，或同月多人按持股比例同步增加的「按比例認購」特徵）→
  ESO 員工認股（經理人小量同步）→ BUY 市場買進（推定）；Δ<0 為 SELL。
CI、ESO 降權 ×0.3；XR、NEW、EXIT 不計。
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from .holdings import is_self, role_of

ROLE_PRIORITY = ["chair", "ceo", "cfo", "director", "major", "exec", "indep", "other"]
ROLE_WEIGHT = {"chair": 1.5, "ceo": 1.5, "cfo": 1.3, "director": 1.0, "major": 1.0, "exec": 0.8, "indep": 1.0, "other": 1.0}
ROLE_ZH = {"chair": "董事長", "ceo": "總經理", "cfo": "財會主管", "director": "董事", "major": "大股東", "exec": "經理人",
           "indep": "獨立董事", "other": "其他"}
DOWNWEIGHT = 0.3
ESO_MAX_LOTS = 20
CI_MIN_RATIO = 0.01


def people(rows: list[dict]) -> dict[str, dict]:
    """月報逐人列 → {姓名: {'held': 股, 'role': 最高職稱類別, 'titles': [...]}}（排除法人代表人列；同名取最大值）。"""
    out: dict[str, dict] = {}
    for r in rows:
        if not is_self(r["title"]):
            continue
        role = r.get("role") or role_of(r["title"])
        e = out.setdefault(r["name"], {"held": 0, "role": role, "titles": []})
        e["held"] = max(e["held"], r.get("held") or 0)
        e["titles"].append(r["title"])
        if ROLE_PRIORITY.index(role) < ROLE_PRIORITY.index(e["role"]):
            e["role"] = role
    return out


@dataclass
class Move:
    name: str
    role: str
    prev: int          # 股
    cur: int
    src: dict = field(default_factory=dict)   # 來源 → 股（SELL 為負）

    @property
    def delta(self):
        return self.cur - self.prev


def prorata_ratio(moves: list[Move]) -> float | None:
    """同月多人按持股比例同步增加（現增認購／配股的特徵）→ 回傳共同比例；否則 None。"""
    ratios = [m.delta / m.prev for m in moves if m.prev > 0 and m.delta > 0]
    holders = [m for m in moves if m.prev > 0]
    if len(ratios) < 3 or len(ratios) < 0.5 * len(holders):
        return None
    med = statistics.median(ratios)
    if med < CI_MIN_RATIO:
        return None
    close = [x for x in ratios if abs(x - med) <= 0.1 * med]
    return med if len(close) >= max(3, 0.6 * len(ratios)) else None


def classify(prev_rows: list[dict], cur_rows: list[dict], xr_ratio: float = 0.0, ci_event: bool = False,
             xr_event: dict | None = None) -> dict:
    """單一月份轉換（prev 月底 → cur 月底）的逐人分類。
    xr_ratio：已知配股率（每股配發股數，例 0.08＝配 0.8 元）。
    xr_event：該月（或前一月）除權事件 {'kind': '權'|'權息', 'ratio': 前收/參考−1 或 None}（TWT49U）。
      同月多人按比例增加時：比例≈ratio 或事件為「權息」→ 配股（XR）；比例不符的「權」→ 現金增資認購（CI）。
    ci_event：人工事件表（私募等）。"""
    P, C = people(prev_rows), people(cur_rows)
    moves: list[Move] = []
    new = [n for n in C if n not in P]
    exit_ = [n for n in P if n not in C]
    for n in C:
        if n in P:
            moves.append(Move(n, C[n]["role"], P[n]["held"], C[n]["held"]))
    pr = prorata_ratio(moves)
    xr_by_event = False
    exact = bool(xr_event) and xr_event.get("stock_ratio") is not None   # 上櫃：除權息表直接給配股率與認購率
    if exact:
        if xr_event["stock_ratio"] > 0 and not xr_ratio:
            xr_ratio = xr_event["stock_ratio"]
        if xr_event.get("sub_ratio", 0) > 0:
            ci_event = True
    if pr and not xr_ratio and xr_event and not exact:
        if xr_event.get("kind") == "權息" or (xr_event.get("ratio") and abs(pr - xr_event["ratio"]) <= 0.005):
            xr_ratio, xr_by_event = pr, True
    if xr_event and not exact and xr_event.get("kind") == "權" and not xr_by_event:
        ci_event = True   # 「權」但增加不符配股率 → 現金增資除權：本月增加視為認購（含員工認購）
    ci_inferred = bool(pr) and not (xr_ratio and abs(pr - xr_ratio) <= 0.005)
    small_mgr = [m for m in moves if m.role in ("exec", "cfo", "ceo") and 0 < m.delta <= ESO_MAX_LOTS * 1000]
    eso_month = len(small_mgr) >= 2
    for m in moves:
        d = m.delta
        if d < 0:
            m.src["SELL"] = d
            continue
        if d == 0:
            continue
        if xr_ratio and m.prev > 0:
            xr = min(d, round(m.prev * xr_ratio))
            if abs(d / m.prev - xr_ratio) <= (0.1 * xr_ratio if xr_by_event else (0.002 if exact else 0.005)):
                xr = d
            if xr:
                m.src["XR"] = xr
                d -= xr
        if d <= 0:
            continue
        if (ci_event or ci_inferred) and d >= m.prev * CI_MIN_RATIO:
            m.src["CI"] = d
        elif eso_month and m in small_mgr:
            m.src["ESO"] = d
        else:
            m.src["BUY"] = d
    return {"moves": moves, "new": new, "exit": exit_, "prorata": pr, "ci_inferred": ci_inferred,
            "ci_event": ci_event, "xr_ratio": xr_ratio, "xr_event": xr_event,
            "xr_used": xr_by_event or any(m.src.get("XR") for m in moves), "eso_month": eso_month}


def adj_of(t: dict) -> float:
    """單月調整後淨增持（股）。"""
    s = 0.0
    for m in t["moves"]:
        s += m.src.get("BUY", 0) + DOWNWEIGHT * (m.src.get("CI", 0) + m.src.get("ESO", 0)) + m.src.get("SELL", 0)
    return s


def routine_flags(history: list[list[dict]]) -> dict[str, str]:
    """history：最新月之前的連續 12 個月逐人列（舊→新，可含缺月 None）。
    過去 12 個月每月都增加（員工持股信託型）→ routine；歷史不足 12 個月 → unknown；其餘 opportunistic。"""
    months = [h for h in history if h is not None]
    if len(history) < 12 or len(months) < 12:
        return {}
    seqs = [people(h) for h in months]
    flags = {}
    for n in seqs[-1]:
        ups = 0
        for a, b in zip(seqs, seqs[1:]):
            if n in a and n in b and b[n]["held"] > a[n]["held"]:
                ups += 1
        flags[n] = "routine" if ups >= len(seqs) - 1 else "opportunistic"
    return flags


def analyze(series: list[list[dict]], xr: list | None = None, ci: list[bool] | None = None,
            history: list[list[dict] | None] | None = None) -> dict:
    """series：[M0, Mm, M1] 三個月逐人列；xr、ci：對應 Mm、M1 兩次轉換的除權事件（dict 或配股率 float）與人工事件。"""
    xr = xr or [None, None]
    ci = ci or [False, False]
    args = lambda x: ({"xr_event": x} if isinstance(x, dict) else {"xr_ratio": x or 0.0})
    t1 = classify(series[0], series[1], ci_event=ci[0], **args(xr[0]))
    x2 = xr[1]
    if t1["xr_used"] and isinstance(x2, dict) and isinstance(xr[0], dict) and x2.get("date") == xr[0].get("date"):
        x2 = None   # 同一次除權已在上個月用掉（東森 10 月配股），不重複套用
    t2 = classify(series[1], series[2], ci_event=ci[1], **args(x2))
    flags = routine_flags(history) if history is not None else {}
    lots = lambda x: round(x / 1000)
    src_tot = {k: 0 for k in ("BUY", "XR", "CI", "ESO", "SELL")}
    buyers: dict[str, dict] = {}
    for t in (t1, t2):
        for m in t["moves"]:
            for k, v in m.src.items():
                src_tot[k] += v
            if m.src.get("BUY"):
                b = buyers.setdefault(m.name, {"name": m.name, "role": m.role, "buy": 0, "prev": m.prev})
                b["buy"] += m.src["BUY"]
    for b in buyers.values():
        b["routine"] = flags.get(b["name"], "unknown") if flags else "unknown"
    # 例行者的 BUY 不計入調整後淨增持
    routine_buy = sum(b["buy"] for b in buyers.values() if b["routine"] == "routine")
    adj1, adj2 = adj_of(t1), adj_of(t2)
    if routine_buy:
        share2 = {b["name"]: sum(m.src.get("BUY", 0) for m in t2["moves"] if m.name == b["name"]) for b in buyers.values()}
        r2 = sum(v for k, v in share2.items() if buyers[k]["routine"] == "routine")
        adj2 -= r2
        adj1 -= routine_buy - r2
    adj = adj1 + adj2
    buy_total = sum(b["buy"] for b in buyers.values())
    opp = sum(b["buy"] for b in buyers.values() if b["routine"] == "opportunistic")
    unknown = all(b["routine"] == "unknown" for b in buyers.values()) if buyers else True
    weighted = sum(b["buy"] * ROLE_WEIGHT.get(b["role"], 1.0) for b in buyers.values() if b["routine"] != "routine")
    cluster = len([m for m in t2["moves"] if m.src.get("BUY") and flags.get(m.name) != "routine"])
    pos = src_tot["BUY"] + src_tot["XR"] + src_tot["CI"] + src_tot["ESO"]
    intens = [b["buy"] / (b["prev"] or b["buy"]) for b in buyers.values()]
    return {
        "adj_lots": lots(adj), "adj_seg": [lots(adj1), lots(adj2)],
        "sources": {k: lots(v) for k, v in src_tot.items()} | {"NEW": len(t1["new"]) + len(t2["new"])},
        "names_new": t1["new"] + t2["new"], "names_exit": t1["exit"] + t2["exit"],
        "buyers": sorted([{"name": b["name"], "role": b["role"], "role_zh": ROLE_ZH[b["role"]], "lots": lots(b["buy"]),
                           "routine": b["routine"], "intensity": round(b["buy"] / (b["prev"] or b["buy"]), 4)}
                          for b in buyers.values()], key=lambda x: -x["lots"]),
        "cluster_n": cluster,
        "weighted_share": (weighted / adj) if adj > 0 else 0.0,
        "routine_share": (routine_buy / buy_total) if buy_total else None,
        "opp_share": None if unknown else ((opp / buy_total) if buy_total else 0.0),
        "ci_share": (src_tot["CI"] / pos) if pos else 0.0,
        "intensity": (sum(b["buy"] * i for b, i in zip(buyers.values(), intens)) / buy_total) if buy_total else 0.0,
        "prorata": [t1["prorata"], t2["prorata"]], "ci_inferred": [t1["ci_inferred"], t2["ci_inferred"]],
        "xr_event": [t1["xr_event"], t2["xr_event"]],
        "has_chair_buy": any(b["role"] in ("chair", "ceo") for b in buyers.values()),
    }
