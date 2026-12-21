"""董監事持股月報 → 公司層級彙總（self／設質／dir），與逐人分析共用的職稱分類（docs/03）。"""
from __future__ import annotations


def role_of(title: str) -> str:
    t = title or ""
    if "代表人" in t:
        return "rep"
    if "獨立董事" in t:
        return "indep"
    if "大股東" in t:
        return "major"
    if "董事長" in t:          # 董事長、副董事長
        return "chair"
    if "總經理" in t and "副總" not in t:
        return "ceo"
    if "財務" in t or "會計" in t:
        return "cfo"
    if any(k in t for k in ("副總", "協理", "經理", "副理")):
        return "exec"
    if "董事" in t or "監察人" in t:
        return "director"
    return "other"


def is_self(title: str) -> bool:
    """「本人」列（排除法人代表人列，其持股另計）。"""
    return "本人" in (title or "") and "代表人" not in (title or "")


def is_dir(title: str) -> bool:
    t = title or ""
    return is_self(t) and ("董事" in t or "監察人" in t) and "獨立" not in t and "大股東" not in t


def aggregate(rows: list[dict]) -> dict:
    """rows：mops.parse_stapap1／openapi.parse_t187ap11 的逐人列（股）。回傳張。

    self、pledged：所有「本人」列加總（與 2026-12 原型口徑一致，可能因法人多席重複揭露而 >100%）。
    dir：董事／監察人本人，**以姓名去重取最大值**後加總（CLAUDE.md：計算水位前先去重；與觀測站官方合計一致）。
    dir_raw：2026-12 原型口徑（董事本人列不去重），僅供對照。
    """
    dir_raw = sum(r.get("held") or 0 for r in rows if is_self(r["title"]) and "董事" in r["title"] and "獨立" not in r["title"])
    self_sh = sum(r.get("held") or 0 for r in rows if is_self(r["title"]))
    pledged = sum(r.get("pledged") or 0 for r in rows if is_self(r["title"]))
    by_name: dict[str, int] = {}
    for r in rows:
        if is_dir(r["title"]):
            by_name[r["name"]] = max(by_name.get(r["name"], 0), r.get("held") or 0)
    lots = lambda x: round(x / 1000)
    return {"self": lots(self_sh), "pledged": lots(pledged), "dir": lots(sum(by_name.values())),
            "dir_raw": lots(dir_raw), "n_rows": len(rows)}


def person_rows(rows: list[dict]) -> list[dict]:
    """存檔用的逐人列（docs/09 insider/YYYY-MM/CODE.json）。"""
    return [{"title": r["title"], "role": role_of(r["title"]), "name": r["name"], "elected": r.get("elected"),
             "held": r.get("held"), "pledged": r.get("pledged"), "pledge_pct": r.get("pledge_pct"),
             "family": r.get("family"), "family_pledged": r.get("family_pledged")} for r in rows]
