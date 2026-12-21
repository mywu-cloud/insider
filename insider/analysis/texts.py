"""每檔理由文字（docs/03「每檔輸出內容」）。只用實際數字；由原型 build3.py 移植。

ctx：{'months': ['9月','10月','11月'], 'rev_month': '11 月', 'start': '10/16', 'eps_label': '前三季'}
"""
from __future__ import annotations


def fmt(n) -> str:
    return f"{n:,}"


def reasons(r: dict, ctx: dict) -> list[str]:
    h, m = r["h"], ctx["months"]
    out = [f"【內部人加碼】董監／經理人／10%大股東本人持股 {m[0]} {fmt(h[0])} → {m[1]} {fmt(h[1])} → {m[2]} {fmt(h[2])} 張，"
           f"兩個月增加 {fmt(r['d_lots'])} 張（占股本 {r['d_pct_sh']:.2f}%，{r['tier']} 等效增持 {r['eq_pct']:.2f}%），"
           f"型態「{r['pattern']}」；董監持股水位：{r['lvtxt']}（該級距合理區間 {r['rng']}）。"]
    pl = r["plr"]
    t = [f"董監設質比例 {pl[0]}% → {pl[2]}%"]
    if r["tr_m"] or r["tr_nm"]:
        t.append(f"區間內申報轉讓：市場賣出 {fmt(r['tr_m'])} 張、非市場移轉 {fmt(r['tr_nm'])} 張（{r['tr_det']}）")
    else:
        t.append("區間內無內部人申報轉讓")
    out.append("【設質與轉讓】" + "；".join(t) + "。")
    out.append(f"【跌深】近 2 個月自高點回落 {abs(r['dd']):.1f}%（{ctx['start']} 起算 {r['ch2m']:+.1f}%）。")
    f = []
    if r["cum"] is not None:
        f.append(f"今年累計營收年增 {r['cum']:+.1f}%")
    if r["yoy"] is not None:
        f.append(f"{ctx['rev_month']}營收年增 {r['yoy']:+.1f}%")
    if r["eps"] is not None:
        f.append(f"{ctx['eps_label']} EPS {r['eps']:.2f} 元")
    if r["opm"] is not None:
        f.append(f"營益率 {r['opm']:.1f}%")
    out.append("【基本面】" + ("、".join(f) if f else "資料暫缺") + "。")
    v = []
    if r["pe"]:
        v.append(f"本益比 {r['pe']:.1f} 倍")
    if r["pb"]:
        v.append(f"股價淨值比 {r['pb']:.2f} 倍")
    if r["yld"] is not None:
        v.append(f"殖利率 {r['yld']:.2f}%")
    out.append("【估值】" + ("、".join(v) if v else "資料暫缺") + "。")
    t10 = r["f10"] + r["i10"]
    out.append(f"【法人籌碼】近 10 日外資 {r['f10']:+,} 張、投信 {r['i10']:+,} 張；近 2 個月外資 {r['f2m']:+,} 張、投信 {r['i2m']:+,} 張，"
               + ("法人近期轉為回補。" if t10 > 0 else "法人仍在調節，需等待籌碼沉澱。"))
    return out


def core(r: dict) -> str:
    bits = [f"內部人{r['pattern']} {fmt(r['d_lots'])} 張（等效增持 {r['eq_pct']:.2f}%）", f"自高點回落 {abs(r['dd']):.0f}%"]
    if r["cum"] is not None and r["cum"] > 15:
        bits.append(f"累計營收年增 {r['cum']:.0f}%")
    if r["eps"] and r["eps"] > 0:
        bits.append(f"EPS {r['eps']:.2f} 元")
    if r["pe"] and r["pe"] < 15:
        bits.append(f"本益比 {r['pe']:.1f} 倍")
    if r["pb"] and r["pb"] < 1:
        bits.append(f"淨值比 {r['pb']:.2f} 倍")
    if r["yld"] and r["yld"] >= 4:
        bits.append(f"殖利率 {r['yld']:.1f}%")
    if r["f10"] + r["i10"] > 0:
        bits.append("法人近 10 日回補")
    return "、".join(bits) + "。"


def auto_notes(r: dict) -> list[str]:
    """由資料規則自動產生的風險提醒（不含需要外部資訊判斷的說明）。"""
    n = []
    if r["dir_pct"] > 100:
        n.append("董監持股率因法人董事多席重複揭露而偏高，僅供參考。")
    pl = r["plr"]
    if pl[2] - pl[0] >= 5:
        n.append(f"董監設質比例由 {pl[0]}% 升至 {pl[2]}%（+{pl[2] - pl[0]:.1f} 個百分點），持股增加可能伴隨質押融資。")
    elif pl[2] > 30:
        n.append(f"董監設質比例 {pl[2]}%，超過 30%。")
    if r["tr_m"] > 0:
        n.append(f"區間內有市場賣出申報 {fmt(r['tr_m'])} 張（{r['sell_flag']}）。")
    if r["pattern"] == "增減互見":
        a, b = r["h"][1] - r["h"][0], r["h"][2] - r["h"][1]
        n.append(f"兩個月增減 {a:+,} / {b:+,} 張，型態「增減互見」。")
    if r["d_pct_sh"] >= 5:
        n.append(f"兩個月增持占股本 {r['d_pct_sh']:.1f}%，幅度異常大，可能含現增／私募或董事改選，請至觀測站確認明細。")
    return n
