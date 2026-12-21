import json
rows=json.load(open('rows2.json',encoding='utf8'))
EXCL={'3532':'本益比 167 倍，估值失真（人工剔除）','6830':'本益比 279 倍，估值失真（人工剔除）'}
THEME={'6191':'PCB（華新集團）','7788':'繼電器','2614':'東森集團控股（媒體／零售）','2467':'PCB／先進封裝製程設備','5469':'PCB（華新集團）','2465':'NVIDIA 專業繪圖卡／AI 工作站','2890':'金控','6239':'記憶體封測','2481':'功率離散元件','8021':'PCB 鑽針','1717':'樹脂／電子材料','6277':'KVM／IT 架構管理','4763':'化學','6415':'類比 IC（電源管理）','9958':'離岸風電水下基礎','6834':'被動元件／感測元件','2439':'聲學元件／耳機','2301':'電源供應器','2812':'銀行','1504':'電機／馬達'}
NOTE={
'2465':'內部人增持集中在 11 月，與 11 月定價的私募現增時間吻合，應主要為內部人參與私募，而非市場買進；10 月小減 5 張，型態判為「增減互見」。',
'2890':'11 月增持時間與永豐金 2026 年現金增資（每股 35.15 元）吻合，增持應多來自現增認購；另子公司經理人／法人董事代表人申報一般交易賣出合計 886 張（占增持 1.7%，扣 3 分）。',
'2614':'東森 115 年度辦理現金增資 1.25 萬張且今年配股 0.8 元，增持可能含現增認購與配股；帳面殖利率 11% 可能含一次性因素；營收年減。',
'2812':'台中銀今年配股 0.67 元且有逐年現增慣例，增持可能主要來自配股與現增，非市場買進；董監質押比 44.6%（扣 5 分）。',
'2481':'董監設質比例由 15.8% 升至 30.3%（+14.5 個百分點），持股增加可能伴隨質押融資，需警覺資金壓力（扣 10 分）。',
'2467':'董監設質比例 30.7%（9 月 27.8%），略升且超過 30%（扣 5 分）。',
'9958':'董監設質比例由 52.7% 升至 59.1%，且增持僅 30 張，偏多訊號偏弱、資金壓力訊號明顯（扣 10 分），列觀察。',
'6415':'增持僅 40 張（等效 0.03%），訊號強度弱，主要靠基本面與跌深加分，列觀察。',
'6834':'11/04 董事申報一般交易賣出 250 張（扣 3 分）；10 月減、11 月增，型態「增減互見」。董監質押比 24%。',
'7788':'10 月增 250 張、11 月小減 9 張，型態「增減互見」；日均量約 2,200 張。',
'6277':'11 月單月增加約 8,000 張（占股本 6.7%），幅度異常大，可能含董事／法人代表異動，建議至公開資訊觀測站確認明細；董監質押比由 25.7% 降至 18.7%。',
'8021':'10 月減、11 月增，型態「增減互見」；董監持股率 8.2% 低於該級距合理區間下限。',
'6239':'董監持股率 7.6%，高於法定成數但低於中大型股合理區間下限 8%。',
'1717':'增持集中在 11 月（單月加碼約 1 萬張）；董監質押比約 24%。',
'4763':'今年累計營收年減 10%（11 月年增 40%）；增持 243 張相對股本偏小。',
'2439':'營收成長偏弱（累計 +3.3%、11 月 −9.4%），以低估值與高殖利率為主要支撐。',
'1504':'跌幅 19.8% 為入選股中較淺者。',
'2301':'董監質押比 4.9%，風險低；增持集中於 11 月。',
'5469':'華新集團相關內部人連續兩個月加碼；外資與投信 2 個月仍賣超，籌碼尚未轉強。',
'6191':'董監持股率因法人董事多席重複揭露而偏高，僅供參考。',
}
def fmt(n): return f"{n:,}"
def reasons(r):
    h=r['h']; out=[]
    out.append(f"【內部人加碼】董監／經理人／10%大股東本人持股 9月 {fmt(h[0])} → 10月 {fmt(h[1])} → 11月 {fmt(h[2])} 張，兩個月增加 {fmt(r['d_lots'])} 張（占股本 {r['d_pct_sh']:.2f}%，{r['tier']} 等效增持 {r['eq_pct']:.2f}%），型態「{r['pattern']}」；董監持股水位：{r['lvtxt']}（該級距合理區間 {r['rng']}）。")
    pl=r['plr']; t=[f"董監設質比例 {pl[0]}% → {pl[2]}%"]
    if r['tr_m'] or r['tr_nm']: t.append(f"區間內申報轉讓：市場賣出 {fmt(r['tr_m'])} 張、非市場移轉 {fmt(r['tr_nm'])} 張（{r['tr_det']}）")
    else: t.append("區間內無內部人申報轉讓")
    out.append("【設質與轉讓】"+"；".join(t)+"。")
    out.append(f"【跌深】近 2 個月自高點回落 {abs(r['dd']):.1f}%（10/16 起算 {r['ch2m']:+.1f}%）。")
    f=[]
    if r['cum'] is not None: f.append(f"今年累計營收年增 {r['cum']:+.1f}%")
    if r['yoy'] is not None: f.append(f"11 月營收年增 {r['yoy']:+.1f}%")
    if r['eps'] is not None: f.append(f"前三季 EPS {r['eps']:.2f} 元")
    if r['opm'] is not None: f.append(f"營益率 {r['opm']:.1f}%")
    out.append("【基本面】"+"、".join(f)+"。")
    v=[]
    if r['pe']: v.append(f"本益比 {r['pe']:.1f} 倍")
    if r['pb']: v.append(f"股價淨值比 {r['pb']:.2f} 倍")
    if r['yld'] is not None: v.append(f"殖利率 {r['yld']:.2f}%")
    out.append("【估值】"+"、".join(v)+"。")
    t10=r['f10']+r['i10']
    out.append(f"【法人籌碼】近 10 日外資 {r['f10']:+,} 張、投信 {r['i10']:+,} 張；近 2 個月外資 {r['f2m']:+,} 張、投信 {r['i2m']:+,} 張，"+('法人近期轉為回補。' if t10>0 else '法人仍在調節，需等待籌碼沉澱。'))
    return out
def core(r):
    bits=[f"內部人{r['pattern']} {fmt(r['d_lots'])} 張（等效增持 {r['eq_pct']:.2f}%）",f"自高點回落 {abs(r['dd']):.0f}%"]
    if r['cum'] is not None and r['cum']>15: bits.append(f"累計營收年增 {r['cum']:.0f}%")
    if r['eps'] and r['eps']>0: bits.append(f"EPS {r['eps']:.2f} 元")
    if r['pe'] and r['pe']<15: bits.append(f"本益比 {r['pe']:.1f} 倍")
    if r['pb'] and r['pb']<1: bits.append(f"淨值比 {r['pb']:.2f} 倍")
    if r['yld'] and r['yld']>=4: bits.append(f"殖利率 {r['yld']:.1f}%")
    if r['f10']+r['i10']>0: bits.append("法人近 10 日回補")
    return "、".join(bits)+"。"
cands=[r for r in rows if r['code'] not in EXCL]
picks=cands[:20]
for i,r in enumerate(picks):
    r['rank']=i+1; r['theme']=THEME.get(r['code'],r['ind']); r['note']=NOTE.get(r['code'],''); r['reasons']=reasons(r); r['core']=core(r)
for r in rows:
    r['excluded']=EXCL.get(r['code'],''); r['picked']=r['code'] in {p['code'] for p in picks}
    r['dir_disp']=('>100%（法人多席重複揭露）' if r['dir_pct']>100 else f"{r['dir_pct']:.1f}%")
prev=['2465','7788','2614','2520','2890','5469','6834','6277','2481','4949','8021','2467','6191','1717','6902','2233','6239','6909','1711','2436']
pc={p['code'] for p in picks}
new=[p['code']+' '+p['name'] for p in picks if p['code'] not in prev]
out=[c for c in prev if c not in pc]
names={r['code']:r['name'] for r in rows}
OUTR={'2520':'日均量 728 張未達 1,000 張','4949':'日均量 741 張未達 1,000 張','6902':'日均量 739 張未達 1,000 張','2233':'日均量 561 張未達 1,000 張','6909':'日均量 908 張未達 1,000 張','1711':'排名第 26（EPS 0.38 元、本益比 95 倍；增持多來自現增）','2436':'排名第 27（增減互見、董監持股率低於區間）'}
diff={'new':new,'out':[f"{c} {names.get(c,{'2520':'冠德','4949':'有成精密','6902':'GOGOLOOK','2233':'宇隆','6909':'創控'}.get(c,''))}：{OUTR.get(c,'')}" for c in out]}
from collections import Counter
funnel=dict(all=1078,dd=290,cand=82,picked=20,pattern=dict(Counter(r['pattern'] for r in rows)),pick_pattern=dict(Counter(r['pattern'] for r in picks)),tiers=dict(Counter(r['tier'] for r in picks)),pl_up=sum(1 for r in rows if r['plr'][2]-r['plr'][0]>=5),sell=sum(1 for r in rows if r['tr_m']>0))
json.dump({'picks':picks,'pool':rows,'diff':diff,'funnel':funnel},open('data3.json','w',encoding='utf8'),ensure_ascii=False)
for r in picks: print(r['rank'],r['code'],r['name'],r['score'],r['core'])
print(diff);print(funnel)
