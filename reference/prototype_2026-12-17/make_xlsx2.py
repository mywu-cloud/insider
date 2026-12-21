import json
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.formatting.rule import CellIsRule,FormulaRule
from openpyxl.utils import get_column_letter as L
D=json.load(open('data3.json',encoding='utf8'));P=D['picks'];POOL=D['pool']
wb=Workbook();F='Arial';RED='D93025';GRN='188038';ORG='B26A00'
hdr=PatternFill('solid',fgColor='2F5BEA');hf=Font(name=F,bold=True,color='FFFFFF',size=10)
warnfill=PatternFill('solid',fgColor='FFF4E0')
bd=Border(bottom=Side(style='thin',color='E4E7EE'))
def H(ws,row,n):
    for c in range(1,n+1):
        x=ws.cell(row,c);x.fill=hdr;x.font=hf;x.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
    ws.row_dimensions[row].height=34
def RG(ws,rng):
    ws.conditional_formatting.add(rng,CellIsRule(operator='greaterThan',formula=['0'],font=Font(name=F,color=RED)))
    ws.conditional_formatting.add(rng,CellIsRule(operator='lessThan',formula=['0'],font=Font(name=F,color=GRN)))
def base(ws,r0,r1,wrapfrom=99):
    for row in ws.iter_rows(min_row=r0,max_row=r1):
        for c in row:
            c.font=Font(name=F,size=10);c.border=bd;c.alignment=Alignment(vertical='top',wrap_text=c.column>=wrapfrom)
def W(ws,ws_w):
    for i,w in enumerate(ws_w): ws.column_dimensions[L(i+1)].width=w
n=len(P)
# --- 規模級距表 ---
st=wb.active;st.title='規模級距表'
st.append(['級距','實收資本額上限(億元)','法定董事最低持股成數 base','合理區間下限','合理區間上限','換算係數(15%÷base)','說明']);H(st,1,7)
TT=[('S1 小型',10,0.10,0.15,0.60,'≤3 億者法定成數為 15%'),('S2 中小型',20,0.075,0.12,0.50,''),('S3 中型',40,0.05,0.10,0.40,''),('S4 中大型',100,0.04,0.08,0.35,''),('S5 大型',500,0.03,0.05,0.30,''),('S6 權值股',1000,0.02,0.03,0.20,''),('S7 超大型權值',999999,0.01,0.01,0.10,'台積電、鴻海、聯發科、金控等')]
for i,t in enumerate(TT):
    r=2+i;st.append([t[0],t[1],t[2],t[3],t[4],f'=0.15/C{r}',t[5]])
base(st,2,8)
for r in range(2,9):
    for c in 'CDE': st[f'{c}{r}'].number_format='0.0%'
    st[f'F{r}'].number_format='0.0"x"'
    for c in 'BCDE': st[f'{c}{r}'].font=Font(name=F,size=10,color='0000FF')
st['A10']='來源：法定成數依「公開發行公司董事監察人股權成數及查核實施規則」；合理區間為實務參考值（藍字為可調整假設）。';st['A10'].font=Font(name=F,size=9,color='6B7385')
W(st,[16,18,22,12,12,18,32])
# --- 評分明細 ---
s2=wb.create_sheet('評分明細')
h2=['排名','代號','名稱','級距','增持占股本%','等效增持%','增持強度(15)','連續性(5)','增持張數(5)','持股水位(5)','內部人小計(30)','跌深(15)','基本面(25)','估值(15)','法人(15)','質押>30%','設質上升','市場賣出','EPS≤0','增持過小','扣分合計','綜合分']
s2.append(['各項得分（等效增持% 以公式引用規模級距表；綜合分＝ROUND(五面向−扣分,1)）']);s2['A1'].font=Font(name=F,bold=True,size=12)
s2.append(h2);H(s2,2,len(h2))
for i,r in enumerate(P):
    row=3+i;s=r['s'];pen=r['pen']
    g=lambda k:next((v for kk,v in pen.items() if kk.startswith(k)),0)
    s2.append([r['rank'],r['code'],r['name'],r['tier'],r['d_pct_sh']/100,f"=E{row}*INDEX('規模級距表'!$F$2:$F$8,MATCH(D{row},'規模級距表'!$A$2:$A$8,0))",
      s['int'],s['con'],s['lots'],s['lvl'],f'=SUM(G{row}:J{row})',s['dd'],s['fund'],s['val'],s['inst'],
      g('質押'),g('設質'),g('市場'),g('EPS'),g('增持<'),f'=SUM(P{row}:T{row})',f'=ROUND(K{row}+L{row}+M{row}+N{row}+O{row}-U{row},1)'])
base(s2,3,2+n)
for row in s2.iter_rows(min_row=3,max_row=2+n):
    row[4].number_format='0.000%';row[5].number_format='0.00%'
    for c in row[6:22]: c.number_format='0.0;-0.0;-'
    for c in row[15:21]: c.font=Font(name=F,size=10,color=ORG)
    row[21].font=Font(name=F,size=10,bold=True,color=RED)
r0=4+n;s2.cell(r0,3,'平均').font=Font(name=F,bold=True)
for c in list(range(7,16))+[22]:
    s2.cell(r0,c,f'=AVERAGE({L(c)}3:{L(c)}{2+n})').number_format='0.0'
W(s2,[5,7,10,14,10,10,9,8,9,9,10,8,9,8,8,8,8,8,7,8,8,8])
s2.freeze_panes='E3'
# --- 精選20 ---
ws=wb.create_sheet('精選20檔',0)
ws['A1']='台股「跌深＋內部人加碼」精選 20 檔（新規則，資料日 2026-12-17，上市股）';ws['A1'].font=Font(name=F,bold=True,size=14)
ws['A2']='新規則：日均量≥1,000 張、股本級距等效增持、加碼連續性、董監持股水位、設質與申報轉讓扣分。紅＝上漲／買超／增加，綠＝下跌／賣超／減少，橘＝風險警示。僅供研究參考，非投資建議。';ws['A2'].font=Font(name=F,size=9,color='6B7385')
hh=['排名','代號','名稱','族群／題材','級距','綜合分','型態','收盤','自高點回落%','2月漲跌%','增持(張)','增持占股本%','等效增持%','董監持股率','合理區間','設質%(9月)','設質%(11月)','市場賣出申報(張)','非市場移轉(張)','累計營收YoY%','11月營收YoY%','前3季EPS','營益率%','本益比','PB','殖利率%','外資10日','投信10日','外資2月','投信2月','核心買點','風險提醒']
ws.append([]);ws.append(hh);H(ws,4,len(hh))
pct=lambda v:None if v is None else v/100
for i,r in enumerate(P):
    row=5+i
    ws.append([r['rank'],r['code'],r['name'],r['theme'],r['tier'],f"=INDEX('評分明細'!$V:$V,MATCH(B{row},'評分明細'!$B:$B,0))",r['pattern'],r['close'],pct(r['dd']),pct(r['ch2m']),r['d_lots'],r['d_pct_sh']/100,
      f"=INDEX('評分明細'!$F:$F,MATCH(B{row},'評分明細'!$B:$B,0))",(None if r['dir_pct']>100 else r['dir_pct']/100),r['rng'],r['plr'][0]/100,r['plr'][2]/100,r['tr_m'],r['tr_nm'],
      pct(r['cum']),pct(r['yoy']),r['eps'],pct(r['opm']),r['pe'],r['pb'],pct(r['yld']),r['f10'],r['i10'],r['f2m'],r['i2m'],r['core'],r['note']])
base(ws,5,4+n,31)
for row in ws.iter_rows(min_row=5,max_row=4+n):
    row[5].font=Font(name=F,size=10,bold=True,color=RED);row[5].number_format='0.0'
    for j in (8,9,13,15,16,19,20,22,25): row[j].number_format='0.0%;-0.0%;-'
    row[11].number_format='0.000%';row[12].number_format='0.00%'
    for j in (10,17,18,26,27,28,29): row[j].number_format='#,##0;-#,##0;-'
    for j in (21,24): row[j].number_format='0.00'
    row[23].number_format='0.0'
    row[31].font=Font(name=F,size=9,color=ORG)
    if row[13].value is None: row[13].value='>100%（重複揭露）'
e=4+n
for col in 'IJKTUAAABACAD'.split() if False else ['I','J','K','T','U','AA','AB','AC','AD']: RG(ws,f'{col}5:{col}{e}')
ws.conditional_formatting.add(f'Q5:Q{e}',FormulaRule(formula=[f'OR(Q5>0.3,Q5-P5>=0.05)'],font=Font(name=F,color=ORG,bold=True),fill=warnfill))
ws.conditional_formatting.add(f'R5:R{e}',CellIsRule(operator='greaterThan',formula=['0'],font=Font(name=F,color=ORG,bold=True),fill=warnfill))
W(ws,[5,7,10,22,13,8,9,8,9,9,10,9,9,10,10,8,8,10,10,10,10,8,8,7,6,7,10,10,10,10,58,48])
ws.freeze_panes='D5'
# --- 內部人持股變化 ---
s3=wb.create_sheet('內部人持股變化')
h3=['代號','名稱','級距','入選','型態','9月持股(張)','10月持股(張)','11月持股(張)','9→10增減','10→11增減','2個月增減','設質%9月','設質%10月','設質%11月','設質變化(pt)','市場賣出申報(張)','非市場移轉(張)','申報轉讓明細','評分']
s3.append(h3);H(s3,1,len(h3))
for i,r in enumerate(sorted(POOL,key=lambda x:-x['score'])):
    row=2+i
    s3.append([r['code'],r['name'],r['tier'],'★' if r['picked'] else ('✕ '+r['excluded'] if r['excluded'] else ''),r['pattern'],r['h'][0],r['h'][1],r['h'][2],f'=G{row}-F{row}',f'=H{row}-G{row}',f'=H{row}-F{row}',
      r['plr'][0]/100,r['plr'][1]/100,r['plr'][2]/100,f'=(N{row}-L{row})*100',r['tr_m'],r['tr_nm'],r['tr_det'],r['score']])
m=1+len(POOL);base(s3,2,m)
for row in s3.iter_rows(min_row=2,max_row=m):
    for j in (5,6,7,8,9,10,15,16): row[j].number_format='#,##0;-#,##0;-'
    for j in (11,12,13): row[j].number_format='0.0%'
    row[14].number_format='+0.0;-0.0;-'
    row[3].font=Font(name=F,size=10,color=RED,bold=True)
for col in 'IJK': RG(s3,f'{col}2:{col}{m}')
s3.conditional_formatting.add(f'O2:O{m}',CellIsRule(operator='greaterThanOrEqual',formula=['5'],font=Font(name=F,color=ORG,bold=True),fill=warnfill))
s3.conditional_formatting.add(f'P2:P{m}',CellIsRule(operator='greaterThan',formula=['0'],font=Font(name=F,color=ORG,bold=True),fill=warnfill))
W(s3,[7,11,13,10,9,12,12,12,10,10,10,9,9,9,10,11,11,50,7]);s3.freeze_panes='C2';s3.auto_filter.ref=f'A1:S{m}'
# --- 買入理由 ---
s4=wb.create_sheet('買入理由')
s4.append(['排名','代號','名稱','核心買點','內部人加碼','設質與轉讓','跌深','基本面','估值','法人籌碼','風險提醒']);H(s4,1,11)
for r in P: s4.append([r['rank'],r['code'],r['name'],r['core']]+[x.split('】',1)[1] for x in r['reasons']]+[r['note']])
for row in s4.iter_rows(min_row=2):
    for c in row: c.font=Font(name=F,size=10);c.alignment=Alignment(wrap_text=True,vertical='top');c.border=bd
    row[10].font=Font(name=F,size=9,color=ORG)
W(s4,[5,7,10,44,52,40,26,40,30,44,40]);s4.freeze_panes='D2'
# --- 候選池 ---
s5=wb.create_sheet('候選池82檔')
h5=['代號','名稱','產業','級距','評分','入選','型態','自高點回落%','2月漲跌%','增持(張)','等效增持%','董監持股率','累計營收YoY%','EPS','本益比','PB','殖利率%','外資10日','投信10日','外資2月','投信2月','設質%11月','市場賣出申報','日均量(張)']
s5.append(h5);H(s5,1,len(h5))
for r in sorted(POOL,key=lambda x:-x['score']):
    s5.append([r['code'],r['name'],r['ind'],r['tier'],r['score'],'★' if r['picked'] else ('✕' if r['excluded'] else ''),r['pattern'],r['dd']/100,(r['ch2m'] or 0)/100,r['d_lots'],r['eq_pct']/100,(None if r['dir_pct']>100 else r['dir_pct']/100),pct(r['cum']),r['eps'],r['pe'],r['pb'],pct(r['yld']),r['f10'],r['i10'],r['f2m'],r['i2m'],r['plr'][2]/100,r['tr_m'],r['vol']])
m5=1+len(POOL);base(s5,2,m5)
for row in s5.iter_rows(min_row=2,max_row=m5):
    for j in (7,8,11,12,16,21): row[j].number_format='0.0%'
    row[10].number_format='0.00%'
    for j in (9,17,18,19,20,22,23): row[j].number_format='#,##0;-#,##0;-'
    row[5].font=Font(name=F,size=10,color=RED,bold=True)
for col in ['H','I','J','M','R','S','T','U']: RG(s5,f'{col}2:{col}{m5}')
W(s5,[7,11,13,13,7,5,9,10,9,10,9,9,11,7,7,6,7,10,10,10,10,8,10,10]);s5.freeze_panes='C2';s5.auto_filter.ref=f'A1:X{m5}'
# --- 週收盤 ---
s6=wb.create_sheet('週收盤走勢')
wk=['10/16','10/22','10/30','11/06','11/13','11/20','11/27','12/04','12/11','12/17']
s6.append(['代號','名稱']+wk+['區間漲跌%','區間最高','自高點回落%']);H(s6,1,15)
for i,r in enumerate(P):
    row=2+i;s6.append([r['code'],r['name']]+r['wk']+[f'=L{row}/C{row}-1',f'=MAX(C{row}:L{row})',f'=L{row}/M{row}-1'])
base(s6,2,1+n)
for row in s6.iter_rows(min_row=2,max_row=1+n):
    row[12].number_format='0.0%';row[14].number_format='0.0%'
RG(s6,f'M2:M{1+n}');RG(s6,f'O2:O{1+n}')
s6['A24']='註：「自高點回落%」此處以週收盤最高計算；主表以區間內日最高價計算，數值略有差異。';s6['A24'].font=Font(name=F,size=9,color='6B7385')
W(s6,[7,11]+[8]*10+[10,9,11])
# --- 方法 ---
s7=wb.create_sheet('方法與免責')
L7=['篩選流程',
'A. 上市普通股 1,078 檔中，近 2 個月（10/16→12/17）自高點回落 ≤−18% 且日均量 ≥1,000 張：290 檔',
'B. 公開資訊觀測站 董監事、經理人、10% 以上大股東「本人」持股合計，115/11 較 115/09 增加：82 檔；再查 115/10 判斷連續性',
'C. 綜合評分（詳見「評分明細」）；人工剔除估值失真：台勝科（本益比 167 倍）、汎銓（279 倍）；取前 20 檔',
'','持股變化判讀','連續加碼：9→10、10→11 兩段皆增加；單月加碼：只有一段增加；增減互見：一增一減',
'設質變化：董監設質比例 11 月 − 9 月；上升代表可能以股票質押融資，需警覺資金壓力',
'申報轉讓：10/16–12/17 公開資訊觀測站「上市公司持股轉讓日報表」，分為市場賣出（一般交易、盤後定價、鉅額）與非市場移轉（洽特定人、贈與、信託）',
'','扣分','質押>30% −5；設質比例較 9 月上升 ≥5 個百分點 −5；市場賣出申報 ≥ 淨增持 50% 或 ≥ 股本 0.5% −8、未達門檻 −3；EPS≤0 −10；增持<30 張 −8（S6、S7 <10 張）',
'','資料來源','臺灣證券交易所：MI_INDEX 每日收盤行情、T86 三大法人、BWIBBU 本益比殖利率淨值比（抓取日 2026-12-17/18）',
'TWSE OpenAPI：t187ap11_L 董監持股（115/11）、t187ap05_L 月營收（115/11）、t187ap14_L 每股盈餘（115Q3 累計）、t187ap03_L 公司基本資料',
'公開資訊觀測站：stapap1 董事監察人持股餘額（115/09、115/10、115/11）、t56sb12 上市公司持股轉讓日報表',
'','限制','僅上市股；內部人增加可能來自現增／私募認購、配股、董事改選或法人代表異動；申報轉讓為「預定」，不代表已成交；12 月異動未納入；董監持股率可能因法人多席重複揭露而偏高',
'','免責聲明','本檔案為資料整理與量化篩選結果，僅供研究參考，不構成任何投資建議或買賣邀約。內部人增持不代表股價必然上漲，跌深股可能續跌；投資前請自行查證原始申報並評估風險。']
for i,t in enumerate(L7):
    c=s7.cell(i+1,1,t);c.font=Font(name=F,size=10,bold=t in('篩選流程','持股變化判讀','扣分','資料來源','限制','免責聲明'));c.alignment=Alignment(wrap_text=True)
s7.column_dimensions['A'].width=140
wb.save('台股跌深內部人加碼精選20檔_新規則_20261217.xlsx')
