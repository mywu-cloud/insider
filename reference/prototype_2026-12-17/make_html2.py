import json
D=json.load(open('data3.json',encoding='utf8'))
html=r'''<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>台股跌深＋內部人加碼 精選20檔（新規則）｜2026-12-17</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
:root{--bg:#f6f7fb;--card:#fff;--ink:#1d2433;--mute:#6b7385;--line:#e4e7ee;--up:#d93025;--down:#188038;--acc:#2f5bea;--warn:#b26a00;--warnbg:#fff4e0}
*{box-sizing:border-box}body{margin:0;font-family:"Helvetica Neue","PingFang TC","Microsoft JhengHei",sans-serif;background:var(--bg);color:var(--ink);font-size:14px}
header{padding:26px 32px 18px;background:linear-gradient(120deg,#fff,#eef2ff);border-bottom:1px solid var(--line)}
h1{margin:0 0 6px;font-size:24px}.sub{color:var(--mute);font-size:13px;line-height:1.65}
.wrap{max-width:1400px;margin:0 auto;padding:20px 24px 40px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:18px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px}.kpi b{display:block;font-size:21px;margin-top:4px}.kpi>span{color:var(--mute);font-size:12px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:18px}.panel h2{font-size:16px;margin:0 0 12px}
.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:10px}
input,select{padding:7px 10px;border:1px solid var(--line);border-radius:8px;font-size:13px;background:#fff}
table{width:100%;border-collapse:collapse;font-size:12.5px}th,td{padding:7px 7px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{background:#f3f5fa;position:sticky;top:0;cursor:pointer;user-select:none;font-weight:600;color:#3a4256;z-index:1}th:hover{background:#e8ecf6}
td.l,th.l{text-align:left}tr:hover td{background:#fafbff}tr.sel td{background:#eef2ff}
.up{color:var(--up)}.down{color:var(--down)}.wn{color:var(--warn);font-weight:700}
.tag{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;background:#eef2ff;color:var(--acc);margin-left:4px}
.pt{display:inline-block;padding:1px 7px;border-radius:6px;font-size:11px}.pt.c{background:#fde8e6;color:var(--up)}.pt.s{background:#eef2ff;color:var(--acc)}.pt.m{background:#f1f3f5;color:#555}
.bar{height:7px;border-radius:4px;background:#e9edf5;overflow:hidden;width:70px;display:inline-block;vertical-align:middle}.bar i{display:block;height:100%;background:linear-gradient(90deg,#ff9a8b,#d93025)}
.grid2{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:18px}.grid2>div{min-width:0}@media(max-width:1050px){.grid2{grid-template-columns:1fr}}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.card .hd{display:flex;justify-content:space-between;align-items:baseline}.card .nm{font-size:16px;font-weight:700}.card .sc{font-size:20px;font-weight:700;color:var(--up)}
.card .th{color:var(--mute);font-size:12px;margin:2px 0 8px}.core{font-size:13px;line-height:1.65;margin:6px 0}
.card ul,#detail ul{margin:6px 0 0;padding-left:18px;color:#3a4256;font-size:12.5px;line-height:1.7}
.note{margin-top:8px;font-size:12px;color:var(--warn);background:var(--warnbg);border-radius:8px;padding:6px 10px;line-height:1.6}
.mini{display:flex;gap:12px;font-size:12px;color:var(--mute);flex-wrap:wrap}.mini b{color:var(--ink)}
.disc{font-size:12.5px;color:#3a4256;line-height:1.75;background:#fff;border:1px dashed #d6dbe6;border-radius:10px;padding:12px 16px}
.tabs{display:flex;gap:6px;margin-bottom:12px;flex-wrap:wrap}.tabs button{border:1px solid var(--line);background:#fff;border-radius:8px;padding:7px 14px;cursor:pointer;font-size:13px}.tabs button.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.mt{border-collapse:collapse;font-size:12.5px;width:auto}.mt td,.mt th{padding:6px 12px;text-align:left}
</style></head><body>
<header><h1>台股「跌深＋內部人加碼」精選 20 檔 <span class="tag">新規則重跑</span></h1>
<div class="sub">資料日 2026-12-17（上市股）｜股價區間 10/16→12/17｜內部人持股：公開資訊觀測站 115/09 → 115/10 → 115/11（董監事、經理人、10%以上大股東「本人」）｜申報轉讓：觀測站「上市公司持股轉讓日報表」10/16–12/17<br>
新規則：日均量 ≥1,000 張、依股本級距換算「等效增持%」、加碼連續性、董監持股水位、設質變化與申報轉讓扣分。台股慣例：<span class="up">紅＝上漲／買超／增加</span>、<span class="down">綠＝下跌／賣超／減少</span>、<span class="wn">橘＝風險警示</span></div></header>
<div class="wrap">
<div class="kpis" id="kpis"></div>
<div class="tabs"><button class="on" data-t="t1">排行總表</button><button data-t="t2">買入理由卡片</button><button data-t="t5">內部人持股變化</button><button data-t="t3">候選池（82 檔）</button><button data-t="t4">方法與說明</button></div>
<div id="t1">
 <div class="grid2">
  <div class="panel"><h2>綜合評分排行（點選列看明細）</h2>
   <div class="toolbar"><input id="q" placeholder="搜尋代號／名稱／題材"><select id="ft"><option value="">全部級距</option></select><select id="fp"><option value="">全部型態</option><option>連續加碼</option><option>單月加碼</option><option>增減互見</option></select></div>
   <div style="max-height:640px;overflow:auto"><table id="tb"><thead></thead><tbody></tbody></table></div></div>
  <div class="panel" id="detail"></div>
 </div>
 <div class="panel"><h2>跌幅 vs 等效增持%（對數）— 泡泡大小＝綜合分，橘色＝有設質上升或市場賣出申報</h2><canvas id="sc" height="105"></canvas></div>
 <div class="panel"><h2>與上一版（舊規則 12/17）名單比較</h2><div id="diff" class="disc"></div></div>
</div>
<div id="t2" style="display:none"><div class="cards" id="cards"></div></div>
<div id="t5" style="display:none"><div class="panel"><h2>候選池 82 檔：三個月內部人持股、設質比例與申報轉讓</h2>
<div class="toolbar"><select id="fp2"><option value="">全部型態</option><option>連續加碼</option><option>單月加碼</option><option>增減互見</option></select><label style="font-size:13px"><input type="checkbox" id="rk"> 只看風險訊號（設質上升／市場賣出）</label></div>
<div style="max-height:700px;overflow:auto"><table id="th"><thead></thead><tbody></tbody></table></div></div></div>
<div id="t3" style="display:none"><div class="panel"><h2>候選池：跌深（回落≥18%、日均量≥1,000 張）且 9→11 月內部人持股增加</h2><div style="max-height:700px;overflow:auto"><table id="tp"><thead></thead><tbody></tbody></table></div></div></div>
<div id="t4" style="display:none">
<div class="panel"><h2>規模級距與內部人持股參考基準</h2>
<table class="mt"><tr><th>級距</th><th>實收資本額</th><th>法定董事最低持股成數（base）</th><th>合理董監持股參考區間</th><th>本次入選</th></tr><tbody id="tier"></tbody></table>
<div class="disc" style="margin-top:10px">法定成數依「公開發行公司董事監察人股權成數及查核實施規則」；合理區間為實務參考值。<b>等效增持%</b>＝增持占股本% ×（15% ÷ base），把不同股本換算成小型股尺度（例：台積電增持 0.05% ≒ 小型股 0.75%）。</div></div>
<div class="panel"><h2>評分方法（滿分 100）</h2><div class="disc">
<b>① 內部人 30</b>：增持強度 15（log10(1+等效增持%×100)/log10(301)×15）＋加碼連續性 5（連續 5／單月 2.5／增減互見 0）＋增持張數 5（log 尺度）＋持股水位 5（區間內以上 5、介於 base 與下限 2.5、低於 base 0）。<br>
<b>② 跌深 15</b>：自近 2 月高點回落，−18% 起算、−48% 滿分。<b>③ 基本面 25</b>：累計營收年增 10＋當月營收年增 5＋EPS>0 5＋營益率 5（金融股 EPS>0 給 3）。<b>④ 估值 15</b>：本益比 6＋淨值比 5＋殖利率 4。<b>⑤ 法人 15</b>：近 10 日外資＋投信買超 6、近 2 月買超 5、投信有買 4。<br>
<b>扣分</b>：董監質押 >30% −5；設質比例較 9 月上升 ≥5 個百分點 −5；市場賣出申報（一般交易／盤後定價／鉅額）≥淨增持 50% 或 ≥股本 0.5% −8，未達門檻 −3；EPS≤0 −10；增持 <30 張 −8（S6、S7 為 <10 張）。綜合分＝五面向和 − 扣分。<br>
<b>人工剔除</b>：台勝科（本益比 167 倍）、汎銓（本益比 279 倍）估值失真。<br><br>
<b>資料來源</b>：臺灣證券交易所（MI_INDEX 收盤行情、T86 三大法人、BWIBBU 本益比殖利率）；TWSE OpenAPI（t187ap11_L 董監持股、t187ap05_L 月營收、t187ap14_L EPS、t187ap03_L 公司基本資料）；公開資訊觀測站（stapap1 董監事持股餘額 115/09–11、上市公司持股轉讓日報表）。<br>
<b>限制</b>：僅上市股（未含上櫃）；內部人增加可能來自現增／私募認購、配股、董事改選或法人代表異動；申報轉讓為「預定」，不代表已成交；月報為 11 月底資料，12 月異動未納入；董監持股率可能因法人多席重複揭露而偏高。</div></div></div>
<div class="disc" style="margin-top:16px">⚠️ <b>免責聲明</b>：本報告僅為資料整理與量化篩選結果，供研究參考，不構成任何投資建議或買賣邀約。內部人增持不代表股價必然上漲；近期台股受 AI 資本支出疑慮影響波動劇烈，跌深股可能續跌。投資前請自行查證公開資訊觀測站原始申報、評估自身風險承受度，並做好資金與停損控管。</div>
</div>
<script>
const D=__DATA__;const P=D.picks,POOL=D.pool,FN=D.funnel;
const cls=v=>v>0?'up':(v<0?'down':'');const f1=v=>v==null||isNaN(v)?'—':(+v).toFixed(1);const f2=v=>v==null||isNaN(v)?'—':(+v).toFixed(2);
const nf=v=>v==null?'—':(v>0?'+':'')+v.toLocaleString();const risk=r=>(r.plr[2]-r.plr[0]>=5)||r.tr_m>0;
const ptag=p=>`<span class="pt ${p==='連續加碼'?'c':p==='單月加碼'?'s':'m'}">${p}</span>`;
const avgDD=(P.reduce((a,r)=>a+r.dd,0)/P.length).toFixed(1);const tot=P.reduce((a,r)=>a+r.d_lots,0);
document.getElementById('kpis').innerHTML=[['精選檔數','20 檔'],['初篩跌深股',FN.dd+' 檔'],['內部人增持',FN.cand+' 檔'],['連續加碼（入選/候選）',`<span class="up">${FN.pick_pattern['連續加碼']} / ${FN.pattern['連續加碼']}</span>`],['設質上升≥5pt（候選）',`<span class="wn">${FN.pl_up} 檔</span>`],['有市場賣出申報（候選）',`<span class="wn">${FN.sell} 檔</span>`],['平均自高點跌幅',`<span class="down">${avgDD}%</span>`],['入選內部人合計增持',`<span class="up">${tot.toLocaleString()} 張</span>`]].map(k=>`<div class="kpi"><span>${k[0]}</span><b>${k[1]}</b></div>`).join('');
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('on'));b.classList.add('on');['t1','t2','t3','t4','t5'].forEach(t=>document.getElementById(t).style.display=t===b.dataset.t?'':'none')});
const cols=[['rank','#'],['code','代號','l'],['name','名稱','l'],['tier','級距','l'],['score','綜合分'],['pattern','型態','l'],['close','收盤'],['dd','高點回落%'],['d_lots','增持(張)'],['eq_pct','等效增持%'],['dir_pct','董監持股率'],['rng','合理區間','l'],['pl','設質%(9→11)'],['tr_m','市場賣出申報(張)'],['cum','累計營收YoY%'],['eps','EPS'],['pe','本益比'],['pb','PB'],['yld','殖利率%'],['f10','外資10日'],['i10','投信10日']];
let sk='score',sd=-1,sel=P[0].code;
[...new Set(P.map(r=>r.tier))].sort().forEach(i=>document.getElementById('ft').insertAdjacentHTML('beforeend',`<option>${i}</option>`));
function cell(k,r){const v=r[k];
 if(k==='score')return `<b class="up">${v}</b> <span class="bar"><i style="width:${v}%"></i></span>`;
 if(k==='pattern')return ptag(v);
 if(['dd','ch2m','cum'].includes(k))return `<span class="${cls(v)}">${f1(v)}</span>`;
 if(['f10','i10','f2m','i2m'].includes(k))return `<span class="${cls(v)}">${nf(v)}</span>`;
 if(k==='d_lots')return `<span class="up">+${v.toLocaleString()}</span>`;
 if(k==='eq_pct')return `<span class="up">${f2(v)}</span>`;
 if(k==='dir_pct')return r.dir_pct>100?'<span title="法人多席重複揭露">&gt;100%*</span>':f1(v)+'%';
 if(k==='pl'){const u=r.plr[2]-r.plr[0];return `<span class="${(u>=5||r.plr[2]>30)?'wn':''}">${r.plr[0]}→${r.plr[2]}</span>`}
 if(k==='tr_m')return v>0?`<span class="wn">${v.toLocaleString()}</span>`:'—';
 if(['pe','yld'].includes(k))return f1(v);if(['eps','pb'].includes(k))return f2(v);
 if(k==='tier')return `<span style="color:var(--mute)">${v}</span>`;
 return v}
function sortv(r,k){return k==='pl'?r.plr[2]:r[k]}
function render(){const q=document.getElementById('q').value.trim(),ft=document.getElementById('ft').value,fp=document.getElementById('fp').value;
 let a=P.filter(r=>(!q||(r.code+r.name+r.theme).includes(q))&&(!ft||r.tier===ft)&&(!fp||r.pattern===fp));
 a.sort((x,y)=>{let u=sortv(x,sk),v=sortv(y,sk);if(u==null)u=-1e9;if(v==null)v=-1e9;return typeof u==='string'?u.localeCompare(v)*sd:(u-v)*sd});
 const t=document.getElementById('tb');t.tHead.innerHTML='<tr>'+cols.map(c=>`<th class="${c[2]||''}" data-k="${c[0]}">${c[1]}${sk===c[0]?(sd>0?' ▲':' ▼'):''}</th>`).join('')+'</tr>';
 t.tBodies[0].innerHTML=a.map(r=>`<tr data-c="${r.code}" class="${r.code===sel?'sel':''}">`+cols.map(c=>`<td class="${c[2]||''}">${cell(c[0],r)}</td>`).join('')+'</tr>').join('');
 t.tHead.querySelectorAll('th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;if(sk===k)sd=-sd;else{sk=k;sd=-1}render()});
 t.tBodies[0].querySelectorAll('tr').forEach(tr=>tr.onclick=()=>{sel=tr.dataset.c;render();detail()});}
['q','ft','fp'].forEach(id=>document.getElementById(id)[id==='q'?'oninput':'onchange']=render);
let ch=[];const wkL=['10/16','10/22','10/30','11/06','11/13','11/20','11/27','12/04','12/11','12/17'];
function detail(){const r=P.find(x=>x.code===sel);const el=document.getElementById('detail');const s=r.s;
 el.innerHTML=`<h2>#${r.rank} ${r.code} ${r.name} <span class="tag">${r.theme}</span> <span class="tag">${r.tier}</span></h2>
 <div class="mini"><span>收盤 <b>${r.close}</b></span><span>回落 <b class="down">${f1(r.dd)}%</b></span><span>增持 <b class="up">+${r.d_lots.toLocaleString()} 張</b></span><span>型態 ${ptag(r.pattern)}</span><span>綜合分 <b class="up">${r.score}</b>${r.pen_total?` <span class="wn">（扣 ${r.pen_total}）</span>`:''}</span></div>
 <p class="core">💡 ${r.core}</p>
 <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px"><div><canvas id="c1" height="210"></canvas></div><div><canvas id="c3" height="210"></canvas></div><div><canvas id="c2" height="210"></canvas></div></div>
 <ul>${r.reasons.map(x=>`<li>${x}</li>`).join('')}</ul>${r.note?`<div class="note">⚠ ${r.note}</div>`:''}`;
 ch.forEach(c=>c.destroy());ch=[];
 ch.push(new Chart(document.getElementById('c1'),{type:'line',data:{labels:wkL,datasets:[{data:r.wk,borderColor:'#188038',backgroundColor:'rgba(24,128,56,.08)',fill:true,tension:.25,pointRadius:2}]},options:{plugins:{legend:{display:false},title:{display:true,text:'週收盤走勢'}},scales:{x:{ticks:{font:{size:9}}}}}}));
 const base=Math.min(...r.h);ch.push(new Chart(document.getElementById('c3'),{data:{labels:['9月','10月','11月'],datasets:[{type:'bar',label:'內部人持股(張)',data:r.h,backgroundColor:['#f3b3ad','#e8776c','#d93025'],yAxisID:'y'},{type:'line',label:'設質比例%',data:r.plr,borderColor:'#b26a00',backgroundColor:'#b26a00',yAxisID:'y1',pointRadius:4}]},options:{plugins:{title:{display:true,text:'內部人持股與設質'},legend:{labels:{font:{size:10},boxWidth:10}}},scales:{y:{min:Math.floor(base*0.98),ticks:{font:{size:9}}},y1:{position:'right',min:0,max:Math.max(40,Math.ceil(Math.max(...r.plr)/10)*10+10),grid:{display:false},ticks:{font:{size:9}}}}}}));
 ch.push(new Chart(document.getElementById('c2'),{type:'radar',data:{labels:['內部人','跌深','基本面','估值','法人'],datasets:[{data:[s.ins/30*100,s.dd/15*100,s.fund/25*100,s.val/15*100,s.inst/15*100],borderColor:'#d93025',backgroundColor:'rgba(217,48,37,.15)',pointRadius:2}]},options:{plugins:{legend:{display:false},title:{display:true,text:'五面向得分率%'}},scales:{r:{min:0,max:100,ticks:{display:false}}}}}));}
render();detail();
const pt=r=>({x:r.dd,y:Math.max(r.eq_pct,0.001),r:Math.max(3,(r.score-35)/2.5),n:r.name,c:r.code});
new Chart(document.getElementById('sc'),{type:'bubble',data:{datasets:[{label:'精選20（無風險訊號）',data:P.filter(r=>!risk(r)).map(pt),backgroundColor:'rgba(217,48,37,.45)',borderColor:'#d93025'},{label:'精選20（設質上升／市場賣出）',data:P.filter(risk).map(pt),backgroundColor:'rgba(230,140,0,.5)',borderColor:'#b26a00'},{label:'其他候選',data:POOL.filter(r=>!r.picked).map(r=>({...pt(r),r:3})),backgroundColor:'rgba(120,130,150,.3)'}]},
options:{plugins:{tooltip:{callbacks:{label:c=>`${c.raw.c} ${c.raw.n}｜回落 ${c.raw.x}%｜等效增持 ${(+c.raw.y).toFixed(2)}%`}}},scales:{x:{title:{display:true,text:'自2月高點回落 %'},reverse:true},y:{type:'logarithmic',title:{display:true,text:'等效增持%（對數）'}}}}});
document.getElementById('diff').innerHTML=`<b class="up">新進 ${D.diff.new.length} 檔</b>：${D.diff.new.join('、')}<br><b class="down">移出 ${D.diff.out.length} 檔</b>：<br>${D.diff.out.join('<br>')}`;
document.getElementById('cards').innerHTML=P.map(r=>`<div class="card"><div class="hd"><div class="nm">#${r.rank} ${r.code} ${r.name}</div><div class="sc">${r.score}</div></div><div class="th">${r.theme}｜${r.tier}｜董監持股率 ${r.dir_disp}（區間 ${r.rng}）</div>
<div class="mini"><span>收盤 <b>${r.close}</b></span><span>回落 <b class="down">${f1(r.dd)}%</b></span><span>增持 <b class="up">+${r.d_lots.toLocaleString()}張</b></span><span>${ptag(r.pattern)}</span><span>設質 <b class="${r.plr[2]-r.plr[0]>=5||r.plr[2]>30?'wn':''}">${r.plr[0]}→${r.plr[2]}%</b></span></div>
<p class="core">💡 ${r.core}</p><ul>${r.reasons.map(x=>`<li>${x}</li>`).join('')}</ul>${r.note?`<div class="note">⚠ ${r.note}</div>`:''}</div>`).join('');
// holdings tab
const hc=[['code','代號','l'],['name','名稱','l'],['tier','級距','l'],['pattern','型態','l'],['h0','9月(張)'],['h1','10月(張)'],['h2','11月(張)'],['a','9→10'],['b','10→11'],['pl','設質% 9/10/11'],['tr_m','市場賣出申報'],['tr_nm','非市場移轉'],['score','評分']];
function rh(){const fp=document.getElementById('fp2').value,rk=document.getElementById('rk').checked;const a=POOL.filter(r=>(!fp||r.pattern===fp)&&(!rk||risk(r))).sort((x,y)=>y.score-x.score);const t=document.getElementById('th');
t.tHead.innerHTML='<tr>'+hc.map(c=>`<th class="${c[2]||''}">${c[1]}</th>`).join('')+'</tr>';
t.tBodies[0].innerHTML=a.map(r=>{const d1=r.h[1]-r.h[0],d2=r.h[2]-r.h[1];const v={code:r.code,name:r.name+(r.picked?' ★':''),tier:r.tier,pattern:ptag(r.pattern),h0:r.h[0].toLocaleString(),h1:r.h[1].toLocaleString(),h2:r.h[2].toLocaleString(),a:`<span class="${cls(d1)}">${nf(d1)}</span>`,b:`<span class="${cls(d2)}">${nf(d2)}</span>`,pl:`<span class="${r.plr[2]-r.plr[0]>=5||r.plr[2]>30?'wn':''}">${r.plr.join(' / ')}</span>`,tr_m:r.tr_m?`<span class="wn" title="${r.tr_det}">${r.tr_m.toLocaleString()}</span>`:'—',tr_nm:r.tr_nm?`<span title="${r.tr_det}">${r.tr_nm.toLocaleString()}</span>`:'—',score:r.score};return '<tr>'+hc.map(c=>`<td class="${c[2]||''}">${v[c[0]]}</td>`).join('')+'</tr>'}).join('');}
document.getElementById('fp2').onchange=rh;document.getElementById('rk').onchange=rh;rh();
// pool
const pc=[['code','代號','l'],['name','名稱','l'],['ind','產業','l'],['tier','級距','l'],['score','評分'],['pattern','型態','l'],['dd','回落%'],['d_lots','增持張'],['eq_pct','等效增持%'],['cum','累計營收%'],['eps','EPS'],['pe','本益比'],['pl','設質%'],['tr_m','市場賣出'],['f10','外資10日'],['i10','投信10日']];
let pk='score',pd=-1;function rp(){const a=[...POOL].sort((x,y)=>{let u=sortv(x,pk),v=sortv(y,pk);if(u==null)u=-1e9;if(v==null)v=-1e9;return typeof u==='string'?u.localeCompare(v)*pd:(u-v)*pd});const t=document.getElementById('tp');
t.tHead.innerHTML='<tr>'+pc.map(c=>`<th class="${c[2]||''}" data-k="${c[0]}">${c[1]}</th>`).join('')+'</tr>';
t.tBodies[0].innerHTML=a.map(r=>'<tr>'+pc.map(c=>`<td class="${c[2]||''}">${c[0]==='score'?(r.picked?'<b class="up">'+r.score+' ★</b>':(r.excluded?`<span class="wn" title="${r.excluded}">${r.score} ✕</span>`:r.score)):cell(c[0],r)}</td>`).join('')+'</tr>').join('');
t.tHead.querySelectorAll('th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;if(pk===k)pd=-pd;else{pk=k;pd=-1}rp()});}rp();
const TT=[['S1 小型','≤10 億','10%（≤3 億為 15%）','15%～60%'],['S2 中小型','10–20 億','7.5%','12%～50%'],['S3 中型','20–40 億','5%','10%～40%'],['S4 中大型','40–100 億','4%','8%～35%'],['S5 大型','100–500 億','3%','5%～30%'],['S6 權值股','500–1,000 億','2%','3%～20%'],['S7 超大型權值','>1,000 億','1%','1%～10%']];
document.getElementById('tier').innerHTML=TT.map(t=>`<tr><td>${t[0]}</td><td>${t[1]}</td><td>${t[2]}</td><td>${t[3]}</td><td>${FN.tiers[t[0]]||0} 檔</td></tr>`).join('');
</script></body></html>'''
html=html.replace('__DATA__',json.dumps(D,ensure_ascii=False))
open('台股跌深內部人加碼精選20檔_新規則_20261217.html','w',encoding='utf8').write(html)
s=html.replace('https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js','t/node_modules/chart.js/dist/chart.umd.js');open('test2.html','w',encoding='utf8').write(s)
