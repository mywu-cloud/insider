import json,math
def f(x):
    try:
        v=float(x); return None if math.isnan(v) else v
    except: return None
fund={}
for it in open('fund.txt',encoding='utf8').read().strip().split(';'):
    p=it.split(','); fund[p[0]]=dict(ind=p[1].replace('電腦及週邊設','電腦及週邊設備'),yoy=f(p[2]),cum=f(p[3]),eps=f(p[4]),opm=f(p[5]),sh=int(p[6]))
hold={}
for it in open('hold.txt',encoding='utf8').read().replace('\n',';').strip(';').split(';'):
    p=it.split(','); hold[p[0]]=[tuple(int(x) for x in s.split(':')) for s in p[1:]]
tr=json.load(open('tr.json',encoding='utf8'))
TIERS=[(3,'S1 小型',15,15,60),(10,'S1 小型',10,15,60),(20,'S2 中小型',7.5,12,50),(40,'S3 中型',5,10,40),(100,'S4 中大型',4,8,35),(500,'S5 大型',3,5,30),(1000,'S6 權值股',2,3,20),(1e9,'S7 超大型權值',1,1,10)]
def tier(cap_yi):
    for lim,name,base,lo,hi in TIERS:
        if cap_yi<=lim: return name,base,lo,hi
clip=lambda x,a,b:max(a,min(b,x))
rows=[]
for l in open('px2.txt',encoding='utf8'):
    p=l.strip().split('|');c=p[0]
    r=dict(code=c,name=p[1],close=f(p[2]),ch2m=f(p[3]),dd=f(p[4]),vol=int(p[5]),f2m=int(p[6]),i2m=int(p[7]),f10=int(p[8]),i10=int(p[9]),yld=f(p[10]),pe=f(p[11]),pb=f(p[12]),wk=[f(x) for x in p[13].split('/')])
    r.update(fund[c]); h=hold[c]
    (s9,p9,d9),(s10,p10,d10),(s11,p11,d11)=h
    r['h']=[s9,s10,s11]; r['plr']=[round(p9/s9*100,1) if s9 else 0,round(p10/s10*100,1) if s10 else 0,round(p11/s11*100,1) if s11 else 0]
    r['dir_lots']=d11
    cap=r['sh']*10000/1e8  # 億元 (張×1000股×10元)
    r['cap_yi']=round(cap,1)
    tn,base,lo,hi=tier(cap); r.update(tier=tn,base=base,rng=f"{lo}%～{hi}%")
    d=s11-s9; r['d_lots']=d; r['d_pct_sh']=d/r['sh']*100; r['d_pct_hold']=d/s9*100 if s9 else 0
    r['eq_pct']=r['d_pct_sh']*15/base
    a=s10-s9; b=s11-s10
    r['pattern']='連續加碼' if a>0 and b>0 else ('單月加碼' if (a>0)!=(b>0) and (a>=0 and b>=0) else ('增減互見' if a*b<0 else '單月加碼'))
    r['dir_pct']=d11/r['sh']*100; r['self_pct']=s11/r['sh']*100
    lvl=r['dir_pct']
    if lvl>=lo: s_lvl=5; lvtxt='合理區間內或以上'
    elif lvl>=base: s_lvl=2.5; lvtxt='高於法定成數、低於合理區間'
    elif r['self_pct']>=base: s_lvl=2.5; lvtxt='董事本人持股偏低，主要由大股東持有'
    else: s_lvl=0; lvtxt='低於法定成數'
    r['lvtxt']=lvtxt
    t=tr.get(c,{'m':0,'nm':0,'det':''}); r['tr_m']=t['m']; r['tr_nm']=t['nm']; r['tr_det']=t['det']
    s_int=clip(math.log10(1+r['eq_pct']*100)/math.log10(301)*15,0,15)
    s_con={'連續加碼':5,'單月加碼':2.5,'增減互見':0}[r['pattern']]
    s_lots=clip(math.log10(1+max(d,0))/math.log10(20001)*5,0,5)
    s_dd=clip((-r['dd']-18)/30*15,0,15)
    s_f=0
    if r['cum'] is not None: s_f+=clip((r['cum']+10)/60*10,0,10)
    if r['yoy'] is not None: s_f+=clip((r['yoy']+10)/60*5,0,5)
    if r['eps'] and r['eps']>0: s_f+=5
    if r['opm'] is not None and r['opm']>5: s_f+=clip(r['opm']/20*5,0,5)
    elif r['opm'] is None and r['eps'] and r['eps']>0: s_f+=3
    s_v=0
    if r['pe'] and r['pe']>0: s_v+=clip((30-r['pe'])/25*6,0,6)
    if r['pb']: s_v+=clip((4-r['pb'])/3.4*5,0,5)
    if r['yld']: s_v+=clip(r['yld']/6*4,0,4)
    s_i=(6 if r['f10']+r['i10']>0 else 0)+(5 if r['f2m']+r['i2m']>0 else 0)+(4 if r['i10']>0 or r['i2m']>0 else 0)
    pen={}
    if r['plr'][2]>30: pen['質押>30%']=5
    if r['plr'][2]-r['plr'][0]>=5: pen['設質比例上升≥5pt']=5
    big= r['tr_m']>=0.5*max(d,1) or r['tr_m']>=0.005*r['sh']
    if r['tr_m']>0: pen['市場賣出申報']=8 if big else 3
    r['sell_flag']='內部人逢高調節' if r['tr_m']>0 and big else ('有市場賣出申報' if r['tr_m']>0 else '')
    if r['eps'] is not None and r['eps']<=0: pen['EPS≤0']=10
    thr=10 if r['tier'].startswith(('S6','S7')) else 30
    if d<thr: pen[f'增持<{thr}張']=8
    R1=lambda x:round(x,1)
    r['s']=dict(int=R1(s_int),con=s_con,lots=R1(s_lots),lvl=s_lvl,dd=R1(s_dd),fund=R1(s_f),val=R1(s_v),inst=s_i)
    r['pen']=pen; r['pen_total']=sum(pen.values())
    r['s']['ins']=R1(r['s']['int']+s_con+r['s']['lots']+s_lvl)
    r['score']=R1(r['s']['int']+s_con+r['s']['lots']+s_lvl+r['s']['dd']+r['s']['fund']+r['s']['val']+s_i-r['pen_total'])
    rows.append(r)
rows.sort(key=lambda r:-r['score'])
for i,r in enumerate(rows[:40]):
    print(i+1,r['code'],r['name'],r['tier'][:2],r['score'],r['pattern'],'Δ',r['d_lots'],'eq',round(r['eq_pct'],2),'lv',round(r['dir_pct'],1),r['s']['lvl'],'pl',r['plr'],'trm',r['tr_m'],r['pen'],'eps',r['eps'],'pe',r['pe'],'opm',r['opm'])
json.dump(rows,open('rows2.json','w',encoding='utf8'),ensure_ascii=False)
from collections import Counter;print(Counter(r['pattern'] for r in rows))
