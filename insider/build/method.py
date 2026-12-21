"""「方法與說明」文字：儀表板方法分頁與 Excel「方法與免責」共用同一份內容（依市場與規則版本產生）。"""
from __future__ import annotations

import html
import math

from .. import DISCLAIMER
from ..markets import MARKETS, screen


def _liq(scr: dict) -> str:
    if scr.get("avg_amt_min_wan"):
        return (f"區間日均成交金額 ≥{scr['avg_amt_min_wan']:,} 萬元，且日均成交量 ≥{scr['avg_vol_min_lots']:,} 張"
                "（以成交金額衡量進出難易度，張數只是排除成交極少股票的安全網）")
    return f"區間日均成交量 ≥{scr['avg_vol_min_lots']:,} 張"


def _pool_lines(f: dict, scr: dict, mk: str, w: list) -> list[str]:
    steps = scr.get("drawdown_steps") or [scr["drawdown_max"]]
    need = math.ceil(scr["n_picks"] * scr.get("min_cand_ratio", 0))
    rule = (f"回落門檻採階梯式放寬：先用 {-steps[0]}%，若內部人增持候選少於 {need} 檔（精選檔數 ×{scr.get('min_cand_ratio')}），"
            f"依序放寬到 {'、'.join(f'{-x}%' for x in steps[1:])}（下限）。" if len(steps) > 1 else "")
    used = f.get("dd_used", scr["drawdown_max"])
    if isinstance(f.get("all"), int):
        a = (f"A. 回落池：{mk}普通股 {f['all']:,} 檔中，{_liq(scr)}"
             + (f"：{f['liquid']:,} 檔" if f.get("liquid") else "")
             + f"；股價區間（{w[0]}→{w[1]}）自區間最高價回落 ≥{-used}%：{f.get('deep', '—')} 檔"
             + ("（本期已放寬）" if used != steps[0] else "") + "。")
        steps_txt = "；".join(f"≥{-x['drawdown']}% {x['deep']} 檔→候選 {x['cand']}" for x in f.get("dd_steps", []))
        return [a] + ([rule] if rule else []) + ([f"本期各階：{steps_txt}。"] if len(f.get("dd_steps", [])) > 1 else [])
    return [f"A. 回落池：{_liq(scr)}，且自區間最高價回落 ≥{-steps[0]}%。"] + ([rule] if rule else [])


def sections(cur: dict, market: str) -> list[tuple[str, list[str]]]:
    scr = cur.get("screen") or screen(market)
    mk = MARKETS[market]["name"]
    other = MARKETS["O" if market == "L" else "L"]["name"]
    m = cur["insider_months"]
    w = cur["price_window"]
    f = cur.get("funnel") or {}
    v3 = str(cur.get("rules_version", "")).startswith("v3")
    out = [
        ("篩選流程", [
            f"本頁只含{mk}股；{other}股另有獨立名單與頁面（上市、上櫃分開篩選、分開追蹤與回測）。",
            *_pool_lines(f, scr, mk, w),
            f"B. 候選池：董監事、經理人、10% 以上大股東「本人」持股合計 {m[2]} 較 {m[0]} 增加：{f.get('cand', '—')} 檔；再查 {m[1]} 判斷連續性。",
            f"C. 綜合評分 → 人工剔除規則 → 取前 {scr['n_picks']} 檔（符合條件不足時照實際檔數發布，不硬湊）。",
        ]),
        ("評分（滿分 100，各子項四捨五入至小數 1 位）", [
            ("① 內部人 30（v3 逐人分析）：加碼強度 12（以「調整後淨增持」換算等效增持%，log 尺度）＋連續性 4（連續 4／單月 2／增減互見 0）"
             "＋誰在買與群聚 6（職稱加權買進占比 ×3，上限 3；同月 ≥3 人買進 3、2 人 2、1 人 1）＋例行性 3（機會性買進占比 ×3，歷史不足時給 1.5）"
             "＋持股水位 5（董監持股率在級距合理區間以上 5、介於法定成數與下限 2.5、低於法定成數 0；以姓名去重）。")
            if v3 else
            ("① 內部人 30（v2 全體合計）：增持強度 15（log10(1+等效增持%×100)/log10(301)×15）＋連續性 5（連續 5／單月 2.5／增減互見 0）"
             "＋增持張數 5（log 尺度）＋持股水位 5。"),
            ("② 跌深 15：回落幅度在流動性合格股票中的百分位 ×15（跌最深＝15、跌最少＝0；門檻放寬的月份仍有鑑別度）。"
             if v3 else "② 跌深 15：(−回落% − 18) / 30 × 15，限 0～15。"),
            "③ 基本面 25：累計營收年增 (x+10)/60×10＋當月營收年增 (x+10)/60×5＋EPS>0 得 5＋營益率>5% 時 opm/20×5（金融股無營益率而 EPS>0 給 3）。",
            "④ 估值 15：本益比 (30−PE)/25×6＋淨值比 (4−PB)/3.4×5＋殖利率 y/6×4。",
            "⑤ 法人 15：近 10 日外資＋投信 >0 得 6、區間合計 >0 得 5、投信近 10 日或區間任一 >0 得 4。",
            "等效增持%＝增持占股本% ×（15% ÷ 法定董事最低持股成數），把不同股本換算成小型股尺度。",
        ]),
        ("逐人分析：持股增加從哪裡來", [
            "依觀測站董監事持股餘額逐人比對每月變化，同一姓名多個職稱只計一次（避免法人董事重複揭露）。",
            "新任／改派（NEW）、解任（EXIT）不計入；配股除權（XR）扣除；現增／私募認購（CI）與員工認股（ESO）降權 ×0.3；其餘增加推定為市場買進（BUY），減少為 SELL。",
            ("配股或現增的判斷：上櫃直接讀櫃買中心除權除息表的「每仟股無償配股」與「按持股比例仟股認購」欄位；"
             if market == "O" else
             "配股或現增的判斷：上市除權息表沒有配股率欄位，以「同月多人按相同比例增加」比對除權價跌幅推算；比例相符為配股、不符為現金增資認購；")
            + "私募不按持股比例，記在人工事件表（config/events.yaml，附來源）。",
            "例行性：過去 12 個月每月都增加者（員工持股信託型）視為例行，其買進不計入。",
            "調整後淨增持＝BUY 全額＋0.3×（CI＋ESO）−SELL；評分與「增持張數」門檻都用調整後數字，原始數字保留顯示。",
        ]),
        ("扣分（風險訊號）", [
            "董監設質比例 >30% −5；設質比例較基期上升 ≥5 個百分點 −5（可累加）。",
            f"區間內市場賣出申報 ≥ {'調整後淨增持' if v3 else '淨增持'} 50% 或 ≥ 股本 0.5% −8（內部人逢高調節）；未達門檻 −3。",
            f"EPS ≤ 0 −10；{'調整後淨增持' if v3 else '增持'} <30 張 −8（S6、S7 為 <10 張）。",
            *(["董事長本人有市場賣出申報 −3；增持中現增／私募占比 >50% −3。"] if v3 else []),
            "人工剔除：本益比 >150 倍、營益率為負但 EPS 為正、設質大增且同時大量市場賣出。",
        ]),
        ("每日追蹤與回測", [
            f"入選後每個交易日記錄收盤、法人、累積報酬與相對{MARKETS[market]['bench']}的超額報酬；"
            "收盤 ≤ 入選價 −10% 標 STOP、≤ −5% 標 WATCH，當日有內部人市場賣出申報標 SELL。",
            "每檔追蹤 60 個交易日後結案，累積 5／20／60 日報酬統計；樣本少於 30 只列數字、不下結論。",
            "v3 為正式版期間，另以 v2 同檔數名單作對照，只用於回測比較。",
        ]),
        ("限制", [
            f"僅{mk}股（不含興櫃）；月報為 {m[2]} 月底資料，之後的異動未納入；申報轉讓為「預定」，不代表已成交；"
            "配股／現增判斷與例行性屬規則推定，少見情況可能誤判；董監持股率可能因法人多席重複揭露而偏高。",
        ]),
    ]
    return out


def method_html(cur: dict, market: str) -> str:
    parts = []
    for h, ps in sections(cur, market)[1:-1]:   # 篩選流程與限制另有版面
        parts.append(f"<b>{html.escape(h)}</b><br>" + "<br>".join(html.escape(p) for p in ps))
    return "<br><br>".join(parts)


def method_lines(cur: dict, market: str) -> list[str]:
    lines = []
    for h, ps in sections(cur, market):
        lines += [h, *ps, ""]
    return lines + ["免責聲明", DISCLAIMER]
