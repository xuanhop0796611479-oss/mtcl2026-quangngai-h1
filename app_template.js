// Kỳ báo cáo theo đồng hồ máy; ngày số liệu được giữ riêng, không đổi thành ngày hôm nay.
const reportNow = new Date();
const reportPad = n => String(n).padStart(2, '0');
const reportMonth = reportPad(reportNow.getMonth() + 1);
const reportYear = reportNow.getFullYear();
function reportParseDate(raw, fallbackYear) {
  const hit = String(raw || '').trim().match(/^(\d{1,2})\/(\d{1,2})(?:\/(\d{4}))?$/);
  if (!hit) return null;
  const day = Number(hit[1]), month = Number(hit[2]), year = Number(hit[3] || fallbackYear);
  const dt = new Date(year, month - 1, day);
  if (dt.getFullYear() !== year || dt.getMonth() !== month - 1 || dt.getDate() !== day) return null;
  return dt;
}
const reportYearHint = (String(D.xa_date || D.cell4g_date || '').match(/\/(\d{4})$/) || [])[1] || reportYear;
const reportDates = (D.daily || []).map(x => reportParseDate(x.date, reportYearHint)).filter(Boolean);
const reportLatest = reportDates.length ? new Date(Math.max(...reportDates.map(x => x.getTime()))) : null;
const reportIsCurrent = dt => !!dt && dt.getMonth() === reportNow.getMonth() && dt.getFullYear() === reportYear;
const reportOld = reportLatest && !reportIsCurrent(reportLatest);
const reportDataSuffix = reportOld ? ' (dữ liệu cũ)' : (!reportLatest ? ' (chưa xác định kỳ số liệu)' : '');
const reportMonthlyPeriod = String((D.monthly || {}).period || '');
const reportMonthlyState = reportMonthlyPeriod ? (reportMonthlyPeriod === reportYear + '-' + reportMonth ? '' : 'Dữ liệu cũ') : 'Chưa xác nhận';
const reportMonthlySuffix = reportMonthlyState ? ' (' + reportMonthlyState.toLowerCase() + ')' : '';
const reportMonthlyDetail = reportMonthlyPeriod
  ? (reportMonthlyState ? 'Số liệu tháng thuộc kỳ ' + reportMonthlyPeriod + ', không phải kỳ báo cáo hiện tại.' : 'Đã xác nhận kỳ số liệu tháng: ' + reportMonthlyPeriod + '.')
  : 'Chưa xác định được tháng/năm của số liệu đang hiển thị. Chưa nên dùng làm kết quả tháng hiện tại.';
const reportLabel = 'Lũy kế T' + Number(reportMonth);
const reportEnd = reportIsCurrent(reportLatest) ? reportLatest.getDate() : reportNow.getDate();
const reportFormatDate = dt => reportPad(dt.getDate()) + '/' + reportPad(dt.getMonth() + 1) + '/' + dt.getFullYear();
const reportDateLabel = raw => {
  const dt = reportParseDate(raw, reportYear);
  return raw ? String(raw) + (dt && !reportIsCurrent(dt) ? ' (dữ liệu cũ)' : '') : '—';
};
function reportSyncLabels() {
  const kb = document.getElementById('kyBc');
  if (kb) kb.textContent = '01/' + reportMonth + ' – ' + reportPad(reportEnd) + '/' + reportMonth + '/' + reportYear + ' (' + reportLabel + ')';
  document.querySelectorAll('.jMonth').forEach(el => { el.textContent = Number(reportMonth); });
  const state = document.getElementById('monthlyDataState');
  if (state) {
    state.textContent = reportMonthlyState;
    state.hidden = !reportMonthlyState;
    state.title = reportMonthlyDetail;
    state.setAttribute('aria-label', reportMonthlyState + '. ' + reportMonthlyDetail);
  }
  const freshness = document.getElementById('dataFreshness');
  if (freshness) {
    freshness.textContent = reportLatest
      ? 'Kỳ báo cáo theo tháng hiện tại của máy. KPI trong file đến ngày ' + reportFormatDate(reportLatest) + reportDataSuffix + '. Kỳ dữ liệu tháng: ' + (reportMonthlyPeriod || 'chưa xác định') + '. Đổi nhãn tháng không cập nhật số liệu.'
      : 'Kỳ báo cáo theo tháng hiện tại của máy. Chưa xác định kỳ số liệu KPI; cần kiểm tra file dữ liệu.';
  }
  if(freshness && D.update_status && D.update_status.errors && D.update_status.errors.length) freshness.textContent += ' CẢNH BÁO: ' + D.update_status.errors.join(' | ');
  const snap = document.getElementById('snapDate');
  const gen = document.getElementById('genTs');
  if (snap) snap.textContent = gen && !gen.textContent.includes('__' + 'GENTS__') ? gen.textContent : 'chưa có thời điểm dựng trang';
}
reportSyncLabels();

// ---- nút Cập nhật dữ liệu (Cách 2: chuẩn bị lệnh để gửi trợ lý) ----
(function(){
  var btn=document.getElementById('btnUpdate'),box=document.getElementById('updBox'),msg=document.getElementById('updMsg'),hint=document.getElementById('updHint');
  if(!btn)return;
  btn.addEventListener('click',function(){
    box.style.display=(box.style.display==='none'||!box.style.display)?'block':'none';
    if(box.style.display==='block'&&navigator.clipboard){
      navigator.clipboard.writeText(msg.textContent).then(function(){
        hint.textContent='\u2705 \u0110\u00e3 sao ch\u00e9p c\u00e2u l\u1ec7nh. D\u00e1n v\u00e0o khung chat v\u1edbi tr\u1ee3 l\u00fd \u0111\u1ec3 nh\u1eadn d\u1eef li\u1ec7u m\u1edbi.';
      }).catch(function(){});
    }
  });
})();
const num=v=>(v==null||v==='')?null:(typeof v==='string'?parseFloat(v.replace(',','.')):v);
const T_MTCL=95.5,T_XA=90,T_MLL=41.24;
const BLUE='#1565c0',RED='#e53935',GREEN='#2e7d32',ORANGE='#fb8c00',GREY='#90a4ae';
function gline(v,t,inv){ // inv: lower is better
  return v==null?'':( (inv? v<=t : v>=t)?'ok':'bad');
}
// ---- top cards ----
const m=D.monthly || {};
const monthlyPass = ['mtcl','xa','mll'].every(k=>m[k]!=null) && num(m.mtcl)>=T_MTCL && num(m.xa)>=T_XA && num(m.mll)<=T_MLL;
const siteCount=Number.isInteger(m.sotram)?m.sotram:null;
function reportEscape(v) { return String(v == null ? '—' : (typeof v === 'number' ? v.toLocaleString('vi-VN', {maximumFractionDigits: 2}) : v)).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function card(lbl,val,unit,tgt,status){
  lbl=reportEscape(lbl); val=reportEscape(val); unit=reportEscape(unit); tgt=reportEscape(tgt);
  if(val==='—')status='';
   const cls=status==='ok'?'ok':(status==='bad'?'bad':'warn');
  const stt=status==='ok'?'<span class="st ok">ĐẠT</span>':(status==='bad'?'<span class="st bad">KHÔNG ĐẠT</span>':'');
  return `<div class="card ${cls}"><div class="lbl">${lbl}</div><div class="val">${val}${unit}</div><div class="tg">${tgt}</div>${stt}</div>`;
}
document.getElementById('topcards').innerHTML=
 card('MTCL_2026 (' + reportLabel + ')',m.mtcl,'','Ngưỡng ≥95,5', num(m.mtcl)>=T_MTCL?'ok':'bad')+
 card('Tỷ lệ Xã đạt MTCL',m.xa,'%','Ngưỡng ≥90%', num(m.xa)>=T_XA?'ok':'bad')+
 card('MLL_TIME (' + reportLabel + ')',m.mll,' ph','Ngưỡng ≤41,24', num(m.mll)<=T_MLL?'ok':'bad')+
 card('Số trạm quản lý',siteCount,'','SL Xã/Phường: '+(m.sl_xa == null ? '—' : m.sl_xa),'');
document.querySelectorAll('#topcards .card').forEach((card,i)=>{if(i<3)card.title=reportMonthlyDetail;});
// ---- tabs ----
document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(x=>x.classList.remove('active'));
  b.classList.add('active');document.getElementById('p'+b.dataset.t).classList.add('active');
  requestAnimationFrame(() => Object.values(Chart.instances).forEach(c => {
    if (c.canvas.offsetParent !== null) {
       const canvas=c.canvas;
       // Radial controllers initialized inside display:none can retain infinite coordinates.
       if (!canvas.dataset.visibleReady) {
         const config=c.config._config;config.options=Object.assign({},config.options,{animation:false});
         c.destroy();canvas.dataset.visibleReady='1';new Chart(canvas,config);
       } else {c.resize();c.update('none');}
     }
  }));
}));
const labels=D.daily.map(d=>d.date);
const opt=(min,max,tgt,tlabel,inv)=>({responsive:true,maintainAspectRatio:false,plugins:{legend:{display:true,labels:{boxWidth:12,font:{size:11}}},
  annotation:{}},scales:{y:{min:min,max:max}}});
function targetDS(val,label,color){return {label:label,data:labels.map(()=>val),borderColor:color,borderDash:[6,4],pointRadius:0,borderWidth:1.5,fill:false};}
// MTCL
new Chart(cMtcl,{type:'line',data:{labels,datasets:[
 {label:'MTCL_2026',data:D.daily.map(d=>num(d.mtcl)),borderColor:BLUE,backgroundColor:'rgba(21,101,192,.12)',fill:true,tension:.3,pointRadius:3},
 targetDS(T_MTCL,'Ngưỡng 95,5',RED)]},options:opt(78,101)});
// Xa
new Chart(cXa,{type:'line',data:{labels,datasets:[
 {label:'Tỷ lệ Xã đạt (%)',data:D.daily.map(d=>num(d.xa)),borderColor:'#00897b',backgroundColor:'rgba(0,137,123,.12)',fill:true,tension:.3,pointRadius:3},
 targetDS(T_XA,'Ngưỡng 90%',RED)]},options:opt(60,100)});
// MLL
new Chart(cMll,{type:'bar',data:{labels,datasets:[
 {type:'bar',label:'MLL_TIME (ph)',data:D.daily.map(d=>num(d.mll)),backgroundColor:D.daily.map(d=>num(d.mll)<=T_MLL?'#43a047':'#e53935')},
 {type:'line',...targetDS(T_MLL,'Ngưỡng 41,24',BLUE)}]},options:opt(0,120)});
// HTMT
new Chart(cHtmt,{type:'line',data:{labels,datasets:[
 {label:'HTMT_KPI',data:D.daily.map(d=>num(d.kpi)),borderColor:BLUE,tension:.3,pointRadius:2},
 {label:'HTMT_QOS',data:D.daily.map(d=>num(d.qos)),borderColor:ORANGE,tension:.3,pointRadius:2},
 {label:'HTMT_VHKT',data:D.daily.map(d=>num(d.vhkt)),borderColor:'#8e24aa',tension:.3,pointRadius:2}]},options:opt(50,101)});
// day table
let th='<tr><th>Ngày</th><th>Tỷ lệ Xã (%)</th><th>MTCL_2026</th><th>Đánh giá</th><th>HTMT_KPI</th><th>HTMT_QOS</th><th>HTMT_VHKT</th><th>MLL_TIME</th><th>Traffic (GB)</th></tr>';
D.daily.forEach(d=>{const dat=(d.dg==='DAT');
 th+=`<tr><td>${reportEscape(d.date)}</td><td>${reportEscape(d.xa)}</td><td>${reportEscape(d.mtcl)}</td><td><span class="tag ${reportEscape(dat?'dat':'kd')}">${reportEscape(dat?'ĐạT':'KHÔNG ĐẠT')}</span></td><td>${reportEscape(d.kpi)}</td><td>${reportEscape(d.qos)}</td><td>${reportEscape(d.vhkt)}</td><td>${reportEscape(d.mll)}</td><td>${reportEscape(Math.round(num(d.traffic)).toLocaleString('vi-VN'))}</td></tr>`;});
document.getElementById('tDay').innerHTML=th;
// ---- tab2 monthly ----
document.getElementById('mmini').innerHTML=
 `<div class="c ${reportEscape(num(m.mtcl)>=T_MTCL?'g':'r')}"><div class="v">${reportEscape(m.mtcl)}</div><div class="l">MTCL_2026 (≥95,5)</div></div>`+
 `<div class="c ${reportEscape(num(m.xa)>=T_XA?'g':'r')}"><div class="v">${reportEscape(m.xa)}%</div><div class="l">Tỷ lệ Xã đạt (≥90%)</div></div>`+
 `<div class="c ${reportEscape(num(m.mll)<=T_MLL?'g':'r')}"><div class="v">${reportEscape(m.mll)}</div><div class="l">MLL_TIME phút (≤41,24)</div></div>`+
 `<div class="c o"><div class="v">${reportEscape(siteCount)}</div><div class="l">Số trạm</div></div>`;
new Chart(cRadar,{type:'radar',data:{labels:['HTMT_KPI','HTMT_QOS','HTMT_VHKT','Tỷ lệ Xã'],
 datasets:[{label:reportLabel,data:[num(m.kpi),num(m.qos),num(m.vhkt),num(m.xa)],borderColor:BLUE,backgroundColor:'rgba(21,101,192,.2)'}]},
 options:{responsive:true,maintainAspectRatio:false,scales:{r:{min:80,max:100}}}});
new Chart(cBar2,{type:'bar',data:{labels:['MTCL_2026','Tỷ lệ Xã','MLL_TIME'],datasets:[
 {label:'Thực tế',data:[num(m.mtcl),num(m.xa),num(m.mll)],backgroundColor:BLUE},
 {label:'Ngưỡng',data:[T_MTCL,T_XA,T_MLL],backgroundColor:'#ffb74d'}]},
 options:{responsive:true,maintainAspectRatio:false}});
document.getElementById('mnote').innerHTML=`<b>Nhận xét:</b> Lũy kế tháng ${reportEscape(reportMonth)}/${String(reportYear)}${reportEscape(reportMonthlySuffix)}, MTCL_2026 đạt <b>${reportEscape(m.mtcl)}</b> (${reportEscape(num(m.mtcl)>=T_MTCL?'đạt':'dưới')} ngưỡng 95,5); Tỷ lệ Xã đạt <b>${reportEscape(m.xa)}%</b> (${reportEscape(num(m.xa)>=T_XA?'đạt':'dưới')} 90%); MLL_TIME <b>${reportEscape(m.mll)} phút</b> (${reportEscape(num(m.mll)<=T_MLL?'đạt':'vượt')} ngưỡng 41,24). Đánh giá chung: <b>${reportEscape(monthlyPass?'ĐẠT':'KHÔNG ĐẠT')}</b>.`;
// ---- tab3 ms ----
try{
const s=D.ms.summary;
document.getElementById('msmini').innerHTML=
 `<div class="c"><div class="v">${reportEscape(s.records)}</div><div class="l">Lượt mất sóng</div></div>`+
 `<div class="c o"><div class="v">${reportEscape(s.total_min.toLocaleString('vi-VN'))}</div><div class="l">Tổng phút mất sóng</div></div>`+
 `<div class="c r"><div class="v">${reportEscape(s.ongoing)}</div><div class="l">Đang mất LL</div></div>`+
 `<div class="c"><div class="v">${reportEscape(s.sites)}</div><div class="l">Số trạm liên quan</div></div>`;
const L=D.ms.longest.slice(0,12).reverse();
new Chart(cLong,{type:'bar',data:{labels:L.map(x=>x.site+' ('+x.net+')'),datasets:[{label:'Phút mất LL',data:L.map(x=>x.min),
 backgroundColor:L.map(x=>x.ongoing?'#e53935':'#1565c0')}]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}}}});
const F=D.ms.freq.slice(0,12).reverse();
new Chart(cFreq,{type:'bar',data:{labels:F.map(x=>x.site),datasets:[{label:'Số lần mất sóng',data:F.map(x=>x.count),backgroundColor:'#ef6c00'}]},
 options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}}}});
const ck=Object.keys(D.ms.cause),cv=Object.values(D.ms.cause);
new Chart(cCause,{type:'doughnut',data:{labels:ck,datasets:[{data:cv,backgroundColor:['#1565c0','#e53935','#fb8c00','#8e24aa','#00897b','#90a4ae']}]},
 options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'right',labels:{font:{size:11}}}}}});
const nk=Object.keys(D.ms.net),nv=Object.values(D.ms.net);
new Chart(cNet,{type:'doughnut',data:{labels:nk,datasets:[{data:nv,backgroundColor:['#1565c0','#43a047','#fb8c00','#8e24aa']}]},
 options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'right',labels:{font:{size:11}}}}}});
let ton='<tr><th class="l">Site</th><th>Lớp</th><th class="l">Khu vực</th><th>Phút mất LL</th><th class="l">Bắt đầu</th><th class="l">Nguyên nhân</th></tr>';
if(D.ms.ongoing_list.length===0) ton+='<tr><td colspan=6>Không còn trạm đang mất liên lạc</td></tr>';
D.ms.ongoing_list.forEach(x=>{ton+=`<tr><td class="l"><b>${reportEscape(x.site)}</b></td><td>${reportEscape(x.net)}</td><td class="l">${reportEscape(x.district)}</td><td><span class="tag on">${reportEscape(x.min)}</span></td><td class="l">${reportEscape(x.start)}</td><td class="l">${reportEscape(x.cause||'-')}</td></tr>`;});
document.getElementById('tOn').innerHTML=ton;
let tf='<tr><th>#</th><th class="l">Site</th><th class="l">Khu vực</th><th>Lớp mạng</th><th>Số lần</th><th>Tổng phút</th><th>Dài nhất (ph)</th></tr>';
D.ms.freq.forEach((x,i)=>{tf+=`<tr><td>${reportEscape(i+1)}</td><td class="l"><b>${reportEscape(x.site)}</b></td><td class="l">${reportEscape(x.district)}</td><td>${reportEscape(x.nets)}</td><td><b>${reportEscape(x.count)}</b></td><td>${reportEscape(x.total)}</td><td>${reportEscape(x.max)}</td></tr>`;});
if (!D.ms.freq.length) tf += '<tr><td colspan="7">Không có bản ghi mất sóng trong dữ liệu được nạp.</td></tr>';
document.getElementById('tFreq').innerHTML=tf;
if (!D.ms.longest.length && !D.ms.freq.length) {
  ['cLong','cFreq','cCause','cNet'].forEach(id => {
    const canvas = document.getElementById(id);
    if (canvas) {
      const note = document.createElement('p'); note.className = 'note';
      note.textContent = 'Không có dữ liệu để vẽ biểu đồ trong bản được nạp.';
      canvas.parentElement.before(note);
    }
  });
}
}catch(e){ console.error('Loi tab mat song (khong anh huong tab khac):', e); }

// ================= TAB 4: Xã/phường chưa đạt MTCL2026 =================
(function(){
 try{
  const XF = Array.isArray(D.xa_fail) ? D.xa_fail : [];
  const dstr = reportDateLabel(D.xa_date);
  const de = document.getElementById('xaDate'); if(de) de.textContent = dstr || '—';
  const avg = k => { const a=XF.map(x=>num(x[k])).filter(v=>!isNaN(v)&&v!=null); return a.length? (a.reduce((s,v)=>s+v,0)/a.length):0; };
  const mtclVals = XF.map(x=>num(x.mtcl)).filter(v=>!isNaN(v));
  const mmin = mtclVals.length? Math.min(...mtclVals):0;
  const mavg = mtclVals.length? (mtclVals.reduce((s,v)=>s+v,0)/mtclVals.length):0;
  const xm=document.getElementById('xamini');
  if(xm) xm.innerHTML =
    `<div class="c r"><div class="v">${reportEscape(XF.length)}</div><div class="l">Xã/phường chưa đạt</div></div>`+
    `<div class="c o"><div class="v">${reportEscape(mavg? mavg.toFixed(2).replace('.', ','):'-')}</div><div class="l">MTCL_2026 TB nhóm chưa đạt</div></div>`+
    `<div class="c r"><div class="v">${reportEscape(mtclVals.length? mmin.toFixed(2).replace('.', ','):'-')}</div><div class="l">MTCL_2026 thấp nhất</div></div>`+
    `<div class="c"><div class="v">${reportEscape(dstr||'-')}</div><div class="l">Ngày số liệu</div></div>`;
  const topN = XF.slice(0,15);
  if(typeof cXaFail!=='undefined' && cXaFail){
    new Chart(cXaFail,{type:'bar',data:{labels:topN.map(x=>x.xa),datasets:[
      {label:'MTCL_2026',data:topN.map(x=>num(x.mtcl)),backgroundColor:'#e53935'},
      {type:'line',label:'Ngưỡng 95,5',data:topN.map(()=>T_MTCL),borderColor:'#1565c0',borderDash:[6,4],pointRadius:0,borderWidth:1.5}
    ]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:true,labels:{boxWidth:12,font:{size:11}}}},scales:{x:{min:0,max:100}}}});
  }
  if(typeof cXaRadar!=='undefined' && cXaRadar){
    new Chart(cXaRadar,{type:'radar',data:{labels:['HTMT_KPI','HTMT_QOS','HTMT_VHKT','HTMT_ANM'],
      datasets:[{label:'TB nhóm chưa đạt',data:[avg('kpi'),avg('qos'),avg('vhkt'),avg('anm')],borderColor:'#e53935',backgroundColor:'rgba(229,57,53,.2)'}]},
      options:{responsive:true,maintainAspectRatio:false,scales:{r:{min:0,max:100}}}});
  }
  let th='<tr><th>#</th><th class="l">Xã/Phường</th><th>MTCL_2026</th><th>Đánh giá</th><th>HTMT_KPI</th><th>HTMT_QOS</th><th>HTMT_VHKT</th><th>HTMT_ANM</th><th>Traffic (GB)</th></tr>';
  if(XF.length===0) th+='<tr><td colspan=9>Không có xã/phường chưa đạt (hoặc chưa lấy được dữ liệu).</td></tr>';
  const f2=v=>(v==null||isNaN(num(v)))?'-':num(v).toFixed(2).replace('.', ',');
  XF.forEach((x,i)=>{th+=`<tr><td>${reportEscape(i+1)}</td><td class="l"><b>${reportEscape(x.xa)}</b></td><td>${reportEscape(f2(x.mtcl))}</td><td><span class="tag kd">${reportEscape(x.dg||'KHÔNG ĐẠT')}</span></td><td>${reportEscape(f2(x.kpi))}</td><td>${reportEscape(f2(x.qos))}</td><td>${reportEscape(f2(x.vhkt))}</td><td>${reportEscape(f2(x.anm))}</td><td>${reportEscape(x.traffic==null?'-':Math.round(num(x.traffic)).toLocaleString('vi-VN'))}</td></tr>`;});
  const el=document.getElementById('tXaFail'); if(el) el.innerHTML=th;
 }catch(e){ console.error('Loi tab Xa/phuong (khong anh huong tab khac):', e); }
})();

// ================= TAB 5: Cell 4G lưu lượng = 0 =================
(function(){
  const G = (D.cell4g && typeof D.cell4g==='object') ? D.cell4g : {list:[],summary:{total:0,zero:0}};
  const GL = Array.isArray(G.list)? G.list : [];
  const gs = G.summary || {total:0,zero:0};
  const dstr = reportDateLabel(D.cell4g_date);
  const de=document.getElementById('g4Date'); if(de) de.textContent = dstr || '—';
  const pct = (gs.total>0)? (gs.zero*100/gs.total):0;
  const gm=document.getElementById('g4mini');
  if(gm) gm.innerHTML =
    `<div class="c r"><div class="v">${reportEscape(gs.zero||GL.length)}</div><div class="l">Cell 4G lưu lượng = 0</div></div>`+
    `<div class="c"><div class="v">${reportEscape((gs.total||0).toLocaleString('vi-VN'))}</div><div class="l">Tổng cell 4G</div></div>`+
    `<div class="c o"><div class="v">${reportEscape(pct.toFixed(2).replace('.', ','))}%</div><div class="l">Tỷ lệ cell = 0</div></div>`+
    `<div class="c"><div class="v">${reportEscape(dstr||'-')}</div><div class="l">Ngày số liệu</div></div>`;
  if(typeof cG4Pie!=='undefined' && cG4Pie){
    const okc=Math.max((gs.total||0)-(gs.zero||GL.length),0);
    new Chart(cG4Pie,{type:'doughnut',data:{labels:['Có lưu lượng','Lưu lượng = 0'],datasets:[{data:[okc, gs.zero||GL.length],backgroundColor:['#2e7d32','#e53935']}]},
      options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'right',labels:{font:{size:11}}}}}});
  }
  // gom theo xã/phường
  const byXa={}; GL.forEach(x=>{const k=x.xa||'(không rõ)'; byXa[k]=(byXa[k]||0)+1;});
  const xk=Object.keys(byXa).sort((a,b)=>byXa[b]-byXa[a]).slice(0,15).reverse();
  if(typeof cG4Xa!=='undefined' && cG4Xa){
    new Chart(cG4Xa,{type:'bar',data:{labels:xk,datasets:[{label:'Số cell = 0',data:xk.map(k=>byXa[k]),backgroundColor:'#ef6c00'}]},
      options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}}}});
  }
  let tg='<tr><th>#</th><th class="l">eUTraCell Old</th><th class="l">eNodeB Old</th><th class="l">Phường/Xã</th><th>TRAFFIC_4G (MB)</th></tr>';
  if(GL.length===0) tg+='<tr><td colspan=5>Không có cell 4G lưu lượng = 0 (hoặc chưa lấy được dữ liệu).</td></tr>';
  GL.forEach((x,i)=>{tg+=`<tr><td>${reportEscape(i+1)}</td><td class="l"><b>${reportEscape(x.cell)}</b></td><td class="l">${reportEscape(x.enb||'-')}</td><td class="l">${reportEscape(x.xa||'-')}</td><td><span class="tag kd">0</span></td></tr>`;});
  const el=document.getElementById('tG4'); if(el) el.innerHTML=tg;
})();

// Every table: global search + per-column search + click-to-toggle sorting.
(function(){
  const normalized = v => String(v).normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
  function key(text){
    text=text.trim();
    const d=text.match(/^(\d{1,2})\/(\d{1,2})(?:\/(\d{4}))?(?:\s+(\d{1,2}):(\d{2}))?$/);
    if(d)return [0,new Date(Number(d[3]||reportYear),Number(d[2])-1,Number(d[1]),Number(d[4]||0),Number(d[5]||0)).getTime()];
    if(/^[+-]?\d+(?:[.,]\d+)*\s*(?:%|ph|phút)?$/.test(text)){
      const clean=text.replace(/\s*(%|ph|phút)$/,'');
      const n=Number(clean.includes(',') ? clean.replace(/\./g,'').replace(',','.') : clean);
      if(Number.isFinite(n))return [0,n];
    }
    return [1,text];
  }
  document.querySelectorAll('table').forEach(table=>{
    const first=table.rows[0];if(!first)return;
    // Preserve TRAFFIC_4G = 0 as the actual cell metric; remove administrative TTKD/Traffic-All columns.
    const remove=Array.from(first.cells).map((c,i)=>/TTKD|^Traffic(?!_4G)/i.test(c.textContent.trim())?i:-1).filter(i=>i>=0).reverse();
    remove.forEach(i=>Array.from(table.rows).forEach(r=>{if(r.cells[i])r.deleteCell(i);}));
    const head=table.createTHead();head.append(first);
    const body=table.tBodies[0] || table.createTBody();
    const rows=Array.from(body.rows);
    const headers=Array.from(first.cells);
    const bar=document.createElement('div');bar.className='table-tools';
    const search=document.createElement('input');search.type='search';search.placeholder='Tìm trong tất cả cột…';search.setAttribute('aria-label','Tìm toàn bảng '+table.id);
    const count=document.createElement('span');bar.append(search,count);
    const wrap=table.closest('.scroll') || table.parentElement;wrap.before(bar);
    const filterRow=head.insertRow();filterRow.className='column-filters';
    const inputs=headers.map((th,i)=>{
      const cell=filterRow.insertCell();const input=document.createElement('input');input.type='search';input.placeholder='Lọc…';input.setAttribute('aria-label','Lọc '+th.textContent.trim());cell.append(input);return input;
    });
    let sortColumn=-1,ascending=true;
    function render(){
      const global=normalized(search.value);
      let visible=rows.filter(r=>(!global || normalized(r.textContent).includes(global)) && inputs.every((inp,i)=>!inp.value || normalized(r.cells[i] ? r.cells[i].textContent : '').includes(normalized(inp.value))));
      if(sortColumn>=0)visible.sort((a,b)=>{
        const ka=key(a.cells[sortColumn]?.textContent||''),kb=key(b.cells[sortColumn]?.textContent||'');
        const result=ka[0]===0 && kb[0]===0 ? ka[1]-kb[1] : String(ka[1]).localeCompare(String(kb[1]),'vi',{numeric:true});
        return ascending?result:-result;
      });
      body.replaceChildren(...visible);count.textContent=visible.length+' / '+rows.length+' dòng';
    }
    headers.forEach((th,i)=>{
      th.tabIndex=0;th.setAttribute('aria-sort','none');
      const indicator=document.createElement('span');indicator.className='sort-indicator';indicator.textContent=' ↕';th.append(indicator);
      function toggle(){ascending=sortColumn===i?!ascending:true;sortColumn=i;headers.forEach((h,j)=>{h.setAttribute('aria-sort',j===i?(ascending?'ascending':'descending'):'none');h.querySelector('.sort-indicator').textContent=j===i?(ascending?' ▲':' ▼'):' ↕';});render();}
      th.addEventListener('click',toggle);th.addEventListener('keydown',e=>{if(e.key==='Enter' || e.key===' '){e.preventDefault();toggle();}});
    });
    search.addEventListener('input',render);inputs.forEach(input=>input.addEventListener('input',render));render();
  });
})();

// ================= TAB 6: Biến động VLR (bổ sung; KHÔNG sửa code 5 tab phía trên) =================
(function(){
  const box=document.getElementById('p6');
  if(!box) return;
  try{
    const CH=(D.vlr_chuan && Array.isArray(D.vlr_chuan.sites))?D.vlr_chuan:null;
    const DL=(D.vlr && Array.isArray(D.vlr.sites))?D.vlr:null;
    const esc=v=>reportEscape(v);
    const norm=s=>String(s==null?'':s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D')
      .replace(/\s+/g,' ').trim().toUpperCase();
    const clean=s=>String(s==null?'':s).replace(/\s+/g,' ').trim();
    const isNum=v=>typeof v==='number'&&isFinite(v);
    const fInt=v=>isNum(v)?Number(v).toLocaleString('vi-VN',{maximumFractionDigits:0}):'—';
    const fDelta=v=>isNum(v)?(v>0?'+':'')+Number(v).toLocaleString('vi-VN',{maximumFractionDigits:0}):'—';
    const fPct=v=>isNum(v)?(v>0?'+':'')+v.toFixed(2).replace('.',',')+'%':'—';
    const ST={up:{t:'Tăng',c:'up'},down:{t:'Giảm',c:'down'},same:{t:'Không đổi',c:'same'},
              'new':{t:'Site mới',c:'new'},na:{t:'Chưa có dữ liệu',c:'na'}};

    const banner=document.getElementById('vlrBanner');
    const baseLbl=document.getElementById('vlrBaseLbl');
    const sumNote=document.getElementById('vlrSummary');
    const baseLabel=CH?clean(CH.label||('VLR chuẩn '+(CH.period||''))):'';
    if(baseLbl) baseLbl.textContent=baseLabel?('('+baseLabel+')'):'';

    const bannerHtml=[];
    if(DL && DL.demo) bannerHtml.push('<div class="vlr-banner demo">⚠️ DỮ LIỆU DEMO: số liệu mô phỏng để xem thử giao diện tab — KHÔNG phải số liệu sMartF thật.</div>');
    if(!CH) bannerHtml.push('<div class="vlr-banner missing">Chưa có dữ liệu VLR chuẩn (data/vlr_chuan.json). Tab chưa thể so sánh biến động.</div>');
    if(!DL) bannerHtml.push('<div class="vlr-banner missing">Chưa có số liệu VLR ngày (báo cáo sMartF “1Thuê bao VLR &gt; SITES &gt; Ngày” chưa được lấy). Các site chuẩn hiển thị trạng thái “Chưa có dữ liệu”.</div>');
    if(banner) banner.innerHTML=bannerHtml.join('');

    const dayMap={};
    if(DL) DL.sites.forEach(s=>{const k=norm(s.site); if(k && !(k in dayMap)) dayMap[k]=s;});
    const rows=[]; const seen={};
    function addRow(b,d){
      const bt=b?Number(b.total):null, dt=d?Number(d.total):null;
      let st='na', delta=null, pct=null;
      if(!CH){ st='na'; }
      else if(!b && d){ st='new'; delta=isNum(dt)?dt:null; }
      else if(b && !d){ st='na'; }
      else if(b && d){
        delta=(isNum(dt)?dt:0)-(isNum(bt)?bt:0);
        pct=(isNum(bt)&&bt>0)?delta*100/bt:null;
        st=delta>0?'up':(delta<0?'down':'same');
      }
      const site=clean((b&&b.site)||(d&&d.site)||'');
      const xa=clean((d&&d.xa)||(b&&b.xa)||'');
      rows.push({site:site, xa:xa, base:b?bt:null, day:d?dt:null, delta:delta, pct:pct, st:st});
    }
    if(CH) CH.sites.forEach(b=>{
      const k=norm(b.site); if(!k||seen[k]) return; seen[k]=1;
      addRow(b, dayMap[k]||null);
    });
    if(DL) DL.sites.forEach(d=>{
      const k=norm(d.site); if(!k||seen[k]) return; seen[k]=1;
      addRow(null, d);
    });

    let sBase=0,sDay=0,matched=0,miss=0,news=0,upN=0,downN=0,sameN=0,newTot=0,missBase=0;
    rows.forEach(r=>{
      if(r.base!=null && r.day!=null){matched++; sBase+=r.base||0; sDay+=r.day||0;}
      if(r.st==='up'){upN++;} else if(r.st==='down'){downN++;} else if(r.st==='same'){sameN++;}
      else if(r.st==='na' && r.base!=null){miss++; missBase+=r.base||0;}
      else if(r.st==='new'){news++; newTot+=(r.day||0);}
    });
    const diff=sBase>0?sDay-sBase:(matched?sDay:null);
    const diffPct=(sBase>0)?diff*100/sBase:null;
    const baseTotal=(CH&&CH.summary&&isNum(Number(CH.summary.total)))?Number(CH.summary.total):(CH?(sBase+missBase):null);

    const mini=document.getElementById('vlrmini');
    if(mini) mini.innerHTML=
      '<div class="c"><div class="v">'+esc(fInt(matched?sDay:null))+'</div><div class="l">VLR ngày (chỉ site khớp chuẩn)</div></div>'+
      '<div class="c '+(diff>0?'g':(diff<0?'r':''))+'"><div class="v">'+esc(fDelta(diff))+'</div><div class="l">Chênh lệch vs chuẩn'+(isNum(diffPct)?' ('+esc(fPct(diffPct))+')':'')+'</div></div>'+
      '<div class="c r"><div class="v">'+esc(fInt(downN))+'</div><div class="l">Site giảm</div></div>'+
      '<div class="c g"><div class="v">'+esc(fInt(upN))+'</div><div class="l">Site tăng</div></div>'+
      '<div class="c"><div class="v">'+esc(fInt(sameN))+'</div><div class="l">Site không đổi</div></div>'+
      '<div class="c o"><div class="v">'+esc(fInt(news))+'</div><div class="l">Site mới (chuẩn = 0)'+(news?' • '+esc(fInt(newTot))+' VLR':'')+'</div></div>'+
      '<div class="c o"><div class="v">'+esc(fInt(miss))+'</div><div class="l">Chưa có dữ liệu (site chuẩn thiếu báo cáo ngày)</div></div>'+
      '<div class="c"><div class="v">'+esc(fInt(baseTotal))+'</div><div class="l">'+esc(baseLabel||'VLR chuẩn')+(CH?' • '+esc(fInt(CH.sites.length))+' site':'')+'</div></div>';

    if(sumNote) sumNote.innerHTML=
      'Ngày số liệu VLR: <b>'+esc(DL?reportDateLabel(DL.date):'—')+'</b> • VLR chuẩn: <b>'+esc(baseLabel||'—')+'</b>'+
      (CH?' ('+esc(fInt(CH.sites.length))+' site)':'')+' • Site khớp: <b>'+esc(fInt(matched))+'</b>'+
      ' • Site mới: '+esc(fInt(news))+(news?' ('+esc(fInt(newTot))+' VLR, không cộng vào tổng)':'')+
      ' • Thiếu dữ liệu: '+esc(fInt(miss))+(miss?' ('+esc(fInt(missBase))+' VLR chuẩn, không cộng vào tổng và không tính giảm 100%)':'')+
      ' • Tổng VLR ngày chỉ cộng các site khớp chuẩn.';

    function mkChart(id,list,color){
      const cv=document.getElementById(id);
      if(!cv || typeof Chart==='undefined') return;
      new Chart(cv,{type:'bar',data:{labels:list.map(r=>r.site),datasets:[{label:'Chênh lệch VLR',data:list.map(r=>r.delta),backgroundColor:color}]},
        options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},
          tooltip:{callbacks:{afterLabel:ctx=>{const r=list[ctx.dataIndex];return 'Phường/Xã: '+((r&&r.xa)||'—');}}}},
          scales:{x:{grid:{color:'#eef2f7'}},y:{ticks:{font:{size:11}}}}}});
    }
    const downList=rows.filter(r=>isNum(r.delta)&&r.delta<0).sort((a,b)=>a.delta-b.delta).slice(0,15);
    const upList=rows.filter(r=>isNum(r.delta)&&r.delta>0).sort((a,b)=>b.delta-a.delta).slice(0,15);
    mkChart('cVlrDown',downList,'#e53935');
    mkChart('cVlrUp',upList,'#2e7d32');

    // Gom theo Phường/Xã — chỉ cộng các site có trong cả chuẩn và báo cáo ngày
    const wards={};
    rows.forEach(r=>{
      const k=norm(r.xa)||'(KHONG RO)';
      const w=wards[k]||(wards[k]={name:clean(r.xa)||'(Không rõ)',nBase:0,nDay:0,nMatch:0,sBase:0,sDay:0,down:0,up:0,miss:0,news:0});
      if(r.base!=null) w.nBase++;
      if(r.day!=null) w.nDay++;
      if(r.base!=null && r.day!=null){
        w.nMatch++; w.sBase+=r.base||0; w.sDay+=r.day||0;
        if(r.delta>0) w.up++; else if(r.delta<0) w.down++;
      } else if(r.base!=null){ w.miss++; }
      else if(r.day!=null){ w.news++; }
    });
    const wardRows=Object.keys(wards).map(k=>{
      const w=wards[k];
      return {name:w.name, nBase:w.nBase, nMatch:w.nMatch, sBase:w.sBase, sDay:w.sDay,
        delta:w.nMatch?w.sDay-w.sBase:null, pct:(w.nMatch&&w.sBase>0)?(w.sDay-w.sBase)*100/w.sBase:null,
        down:w.down, up:w.up, miss:w.miss, news:w.news};
    });

    function buildTable(opts){
      const table=document.getElementById(opts.id); if(!table) return;
      const tools=document.getElementById(opts.tools);
      const state={sc:opts.defaultCol, asc:opts.defaultAsc!==false};
      let searchEl=null,countEl=null,selEl=null;
      if(tools){
        tools.innerHTML='';
        searchEl=document.createElement('input');searchEl.type='search';searchEl.placeholder=opts.placeholder||'Tìm…';
        searchEl.setAttribute('aria-label',opts.placeholder||'Tìm trong bảng');
        tools.appendChild(searchEl);
        if(opts.statusFilter){
          selEl=document.createElement('select');selEl.id='vlrStatus';selEl.setAttribute('aria-label','Lọc theo trạng thái');
          [['ALL','Trạng thái: Tất cả'],['down','Giảm'],['up','Tăng'],['same','Không đổi'],['new','Site mới'],['na','Chưa có dữ liệu']].forEach(p=>{
            const o=document.createElement('option');o.value=p[0];o.textContent=p[1];selEl.appendChild(o);
          });
          tools.appendChild(selEl);
        }
        countEl=document.createElement('span');countEl.className='vlr-count';tools.appendChild(countEl);
      }
      opts.rows.forEach((r,i)=>{
        r._s=norm(opts.search(r));
      });
      const cols=opts.cols;
      function render(){
        const q=norm(searchEl?searchEl.value:'');
        const st=selEl?selEl.value:'ALL';
        let list=opts.rows.filter(r=>{
          if(st!=='ALL' && r.st!==st) return false;
          return !q || r._s.includes(q);
        });
        if(state.sc!=null && cols[state.sc]){
          list=list.slice().sort((a,b)=>{
            const va=cols[state.sc].sort(a), vb=cols[state.sc].sort(b);
            const na=(va==null||va===''||(typeof va==='number'&&!isFinite(va)));
            const nb=(vb==null||vb===''||(typeof vb==='number'&&!isFinite(vb)));
            if(na&&nb) return 0;
            if(na) return 1;               // thiếu dữ liệu luôn xếp cuối
            if(nb) return -1;
            let cmp;
            if(typeof va==='number'&&typeof vb==='number') cmp=va-vb;
            else cmp=String(va).localeCompare(String(vb),'vi',{numeric:true,sensitivity:'base'});
            return state.asc?cmp:-cmp;
          });
        }
        let html='<thead><tr>';
        cols.forEach((c,i)=>{
          const mark=i===state.sc?(state.asc?' ▲':' ▼'):' ↕';
          html+='<th class="'+(c.cls||'')+'" data-ci="'+i+'" aria-sort="'+(i===state.sc?(state.asc?'ascending':'descending'):'none')+'" title="Bấm để sắp xếp">'+
                esc(c.label)+'<span class="sort-indicator">'+mark+'</span></th>';
        });
        html+='</tr></thead><tbody>';
        if(!list.length) html+='<tr><td colspan="'+cols.length+'">'+esc(opts.empty||'Không có dữ liệu.')+'</td></tr>';
        list.forEach((r,i)=>{ html+='<tr>'+cols.map(c=>c.cell(r,i)).join('')+'</tr>'; });
        html+='</tbody>';
        table.innerHTML=html;
        table.querySelectorAll('thead th').forEach(th=>{
          th.addEventListener('click',()=>{
            const i=Number(th.getAttribute('data-ci'));
            state.asc=(state.sc===i)?!state.asc:true;
            state.sc=i; render();
          });
        });
        if(countEl) countEl.textContent=list.length+' / '+opts.rows.length+' dòng';
      }
      if(searchEl) searchEl.addEventListener('input',render);
      if(selEl) selEl.addEventListener('change',render);
      render();
    }

    rows.forEach((r,i)=>{r._i=i;});
    buildTable({
      id:'tVlr', tools:'vlrSiteTools', rows:rows, defaultCol:5, defaultAsc:true, statusFilter:true,
      placeholder:'Tìm theo site / phường xã…', empty:'Không có site nào.',
      search:r=>[r.site,r.xa,ST[r.st].t,r.base,r.day,r.delta].join(' '),
      cols:[
        {label:'#',cls:'',sort:r=>r._i,cell:(r,i)=>'<td>'+(i+1)+'</td>'},
        {label:'Site',cls:'l',sort:r=>r.site,cell:r=>'<td class="l"><b>'+esc(r.site)+'</b></td>'},
        {label:'Phường/Xã',cls:'l',sort:r=>r.xa,cell:r=>'<td class="l">'+esc(r.xa||'—')+'</td>'},
        {label:'VLR chuẩn',sort:r=>r.base!=null?r.base:(CH&&r.day!=null?0:null),cell:r=>'<td>'+(r.base!=null?esc(fInt(r.base)):(CH&&r.day!=null?'0':'—'))+'</td>'},
        {label:'VLR ngày',sort:r=>r.day,cell:r=>'<td>'+(r.day!=null?esc(fInt(r.day)):'—')+'</td>'},
        {label:'Chênh lệch',sort:r=>r.delta,cell:r=>'<td class="'+(r.delta>0?'vlr-up':(r.delta<0?'vlr-down':''))+'">'+esc(fDelta(r.delta))+'</td>'},
        {label:'% thay đổi',sort:r=>r.pct,cell:r=>'<td>'+esc(fPct(r.pct))+'</td>'},
        {label:'Trạng thái',sort:r=>ST[r.st].t,cell:r=>'<td><span class="tag '+ST[r.st].c+'">'+esc(ST[r.st].t)+'</span></td>'}
      ]
    });

    buildTable({
      id:'tVlrXa', tools:'vlrXaTools', rows:wardRows, defaultCol:6, defaultAsc:true, statusFilter:false,
      placeholder:'Tìm theo phường / xã…', empty:'Không có dữ liệu phường/xã.',
      search:r=>[r.name,r.sBase,r.sDay,r.down,r.up,r.miss,r.news].join(' '),
      cols:[
        {label:'#',sort:r=>r.name,cell:(r,i)=>'<td>'+(i+1)+'</td>'},
        {label:'Phường/Xã',cls:'l',sort:r=>r.name,cell:r=>'<td class="l"><b>'+esc(r.name)+'</b></td>'},
        {label:'Site chuẩn',sort:r=>r.nBase,cell:r=>'<td>'+esc(fInt(r.nBase))+'</td>'},
        {label:'Site khớp',sort:r=>r.nMatch,cell:r=>'<td>'+esc(fInt(r.nMatch))+'</td>'},
        {label:'VLR chuẩn (khớp)',sort:r=>r.sBase,cell:r=>'<td>'+esc(fInt(r.sBase))+'</td>'},
        {label:'VLR ngày (khớp)',sort:r=>r.sDay,cell:r=>'<td>'+esc(fInt(r.sDay))+'</td>'},
        {label:'Chênh lệch',sort:r=>r.delta,cell:r=>'<td class="'+(r.delta>0?'vlr-up':(r.delta<0?'vlr-down':''))+'">'+esc(fDelta(r.delta))+'</td>'},
        {label:'% thay đổi',sort:r=>r.pct,cell:r=>'<td>'+esc(fPct(r.pct))+'</td>'},
        {label:'Site giảm',sort:r=>r.down,cell:r=>'<td>'+esc(fInt(r.down))+'</td>'},
        {label:'Site tăng',sort:r=>r.up,cell:r=>'<td>'+esc(fInt(r.up))+'</td>'},
        {label:'Thiếu dữ liệu',sort:r=>r.miss,cell:r=>'<td>'+esc(fInt(r.miss))+'</td>'},
        {label:'Site mới',sort:r=>r.news,cell:r=>'<td>'+esc(fInt(r.news))+'</td>'}
      ]
    });
  }catch(e){ console.error('Loi tab Bien dong VLR (khong anh huong tab khac):', e); }
})();
