"use strict";
const $ = id => document.getElementById(id);
const dataset = JSON.parse($("dataset").textContent);
const icons = {
  grid:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  truck:"M2 17V5h12v12H8M14 9h4l4 5v3h-2m-6 0h2M8 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0m12 0a2 2 0 1 1-4 0 2 2 0 0 1 4 0",
  box:"M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5",
  calendar:"M4 5h16v16H4zM4 10h16M8 3v4m8-4v4",
  pin:"M12 22s8-8 8-13a8 8 0 1 0-16 0c0 5 8 13 8 13ZM15 9a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
  reset:"M3 11a9 9 0 1 1 2 7M3 4v7h7",
  download:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  wallet:"M20 8V5a1 1 0 0 0-1-1H6a3 3 0 0 0 0 6h15v10H6a3 3 0 0 1-3-3V7m18 6h-6v4h6",
  cart:"M2 3h3l3 13h11l3-9H6m4 13a1 1 0 1 1-2 0 1 1 0 0 1 2 0m10 0a1 1 0 1 1-2 0 1 1 0 0 1 2 0",
  clock:"M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 7v5l3 2",
  arrow:"M4 12h16m-6-6 6 6-6 6",
  search:"M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0m-2 5 6 6"
};
function icon(key) {
  return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+icons[key]+'"/></svg>';
}
document.querySelectorAll("[data-icon]").forEach(el => el.innerHTML = icon(el.dataset.icon));
const labels = {
  beleza_saude:"Sức khỏe & sắc đẹp", relogios_presentes:"Đồng hồ & quà tặng",
  cama_mesa_banho:"Chăn ga & đồ vải", esporte_lazer:"Thể thao & giải trí",
  informatica_acessorios:"Phụ kiện máy tính", moveis_decoracao:"Nội thất & trang trí",
  utilidades_domesticas:"Đồ gia dụng",cool_stuff:"Đồ độc lạ",unknown:"Chưa phân loại",
  brinquedos:"Đồ chơi",automotivo:"Phụ kiện ô tô",ferramentas_jardim:"Dụng cụ làm vườn",
  perfumaria:"Nước hoa", telefonia:"Điện thoại",bebe:"Đồ dùng em bé",eletronicos:"Điện tử",
  papelaria:"Văn phòng phẩm",pet_shop:"Thú cưng",moveis_escritorio:"Nội thất văn phòng",
  eletrodomesticos:"Thiết bị gia dụng", instrumentos_musicais:"Nhạc cụ",consoles_games:"Máy chơi game"
};
const title = s => Object.hasOwn(labels,s) ? labels[s] : s.replaceAll("_"," ");
const safe = s => String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const num = (v,d=0) => v==null ? "—" : v.toLocaleString("vi-VN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = v => v==null ? "—" : num(v,2)+"%";
const month = m => m.slice(5)+"/"+m.slice(0,4);
const unique = index => [...new Set(dataset.sales.map(row=>row[index]))].sort();
const months = unique(0);
for(const id of ["start","end"]) months.forEach(m => $(id).add(new Option(month(m),m)));
$("end").value = months.at(-1);
$("state").add(new Option("Tất cả các bang",""));
unique(1).forEach(s => $("state").add(new Option(s,s)));
let page = "overview", metric = "sales", order = 0, direction = -1, exported, chartData;
function group(rows,index,category=false){
  const map = new Map();
  for(const row of rows){
    const key = row[index] ?? "all";
    if(!map.has(key)) map.set(key,Array(category?3:6).fill(0));
    const totals = map.get(key);
    totals.forEach((n,i)=>totals[i]+=row[i+(category?3:2)]);
  }
  return [...map].map(([key,v])=>{
    if(category) return {key,units:v[0],orders:v[1],sales:v[2]/100};
    const [orders,canceled,done,cents,measured,late]=v;
    return {key,orders,canceled,done,sales:cents/100,measured,late,
      rate:measured?100*late/measured:null,average:done?cents/100/done:null};
  });
}
function spark(rows,key,color){
  const values=rows.map(r=>r[key]);
  if(values.filter(v=>v!=null).length<2) return "";
  const top=Math.max(1,...values);
  const path=values.map((v,i)=>v==null?"":((i && values[i-1]!=null?"L":"M")+i*78/(values.length-1)+" "+(29-26*v/top))).join(" ");
  return `<svg class="spark" viewBox="-2 0 82 32" aria-hidden="true"><path d="${path}" stroke="${color}" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}
function cards(total,timeline){
  const data=[
    ["Doanh số","wallet","sales",num(total.sales,2),"BRL","Giá trị hàng đã giao","#087966","#e2f6ef"],
    ["Tổng đơn hàng","cart","orders",num(total.orders),"",num(total.done)+" đơn đã giao","#346add","#eaf1ff"],
    ["Giá trị đơn TB","box","average",num(total.average,2),"BRL","Trên mỗi đơn đã giao","#8559c2","#f3edff"],
    ["Tỷ lệ giao trễ","clock","rate",pct(total.rate),"",num(total.late)+" / "+num(total.measured)+" đơn đủ ngày","#c76724","#fff1e3"]
  ];
  $("kpis").innerHTML=data.map(([label,img,key,v,unit,hint,color,tint])=>
    `<article style="--accent:${color};--tint:${tint}"><div class="label"><i>${icon(img)}</i>${label}</div>
    <strong>${v} <small>${unit}</small></strong><div class="muted">${hint}</div>${spark(timeline,key,color)}</article>`).join("");
}
function plot(){
  const el=$("chart"), rows=chartData;
  if(!rows.length || !rows.some(r=>r[metric]!=null)){
    el.innerHTML='<div class="empty">Không có dữ liệu phù hợp</div>';return;
  }
  const width=el.clientWidth, height=el.clientHeight, left=50, top=12, bottom=height-30;
  const gap=(width-left-8)/rows.length, bar=Math.min(48,gap*.67);
  const max=Math.max(1,...rows.map(r=>r[metric]));
  const pow=10**Math.floor(Math.log10(max/4));
  const step=[1,1.5,2,2.5,3,4,5,6,8,10].find(x=>x*pow>=max/4)*pow;
  const tick=v=>v>=1e6?num(v/1e6,1)+" tr":v>=1000?num(v/1000,v%1000?1:0)+"k":num(v,Number.isInteger(v)?0:2)+(metric==="rate"?"%":"");
  let svg="";
  for(let i=0;i<=4;i++){
    const y=bottom-(bottom-top)*i/4;
    svg+=`<path d="M${left} ${y}H${width-5}" stroke="#e1e8ec" stroke-dasharray="${i?'4 4':'none'}"/>
      <text x="${left-9}" y="${y+4}" text-anchor="end">${tick(i*step)}</text>`;
  }
  const every=Math.max(1,Math.ceil(54/gap));
  rows.forEach((r,i)=>{
    const mid=left+(i+.5)*gap, v=r[metric], h=(bottom-top)*(v??0)/(4*step);
    const desc=month(r.key)+" · "+(metric==="sales"?num(v,2)+" BRL":metric==="rate"?pct(v):num(v)+" đơn");
    svg+=`<g class="bar" tabindex="0" aria-label="${desc}" data-mid="${mid}" data-y="${bottom-h}">
      <rect x="${mid-bar/2}" y="${bottom-h}" width="${bar}" height="${h}" rx="${Math.min(4,bar/3)}" fill="${metric==='rate'?'#d98543':'url(#green)'}"/>
      <rect x="${mid-gap/2}" y="0" width="${gap}" height="${bottom}" fill="transparent"/></g>`;
    if(i%every===0) svg+=`<text x="${Math.min(mid,width-23)}" y="${height-6}" text-anchor="middle">${month(r.key).slice(0,3)+r.key.slice(2,4)}</text>`;
  });
  el.innerHTML=`<svg width="${width}" height="${height}" fill="#627587" font-size="11.5" aria-label="Biểu đồ theo tháng đặt"><defs><linearGradient id="green" x2="0" y2="1"><stop stop-color="#0d8974"/><stop offset="1" stop-color="#35b59c"/></linearGradient></defs>${svg}</svg><div class="tooltip" hidden></div>`;
  const tip=el.querySelector(".tooltip");
  for(const g of el.querySelectorAll(".bar")){
    const show=()=>{
      tip.textContent=g.getAttribute("aria-label");tip.hidden=false;
      tip.style.left=Math.max(0,Math.min(width-tip.offsetWidth, Number(g.dataset.mid)-tip.offsetWidth/2))+"px";
      tip.style.top=(Number(g.dataset.y)-41)+"px";
    };
    g.onpointerenter=g.onfocus=show;
    g.onpointerleave=g.onblur=()=>tip.hidden=true;
  }
}
function rank(rows, shipping){
  const key=shipping?"late":"sales";
  const top=[...rows].sort((a,b)=>b[key]-a[key]).slice(0,6);
  $("rankTitle").textContent=shipping?"Đơn giao trễ theo bang":"Nhóm hàng dẫn đầu";
  $("rankUnit").textContent=shipping?"Số đơn trễ · Theo nơi nhận":"Theo doanh số · BRL";
  $("ranking").innerHTML=top.map(r=>
    `<div><div class="rank"><span>${safe(title(r.key))}</span><b>${num(r[key],shipping?0:2)}</b></div>
    <div class="track"><div style="width:${100*r[key]/Math.max(top[0][key],1)}%"></div></div></div>`).join("")||'<div class="empty">Không có đơn đã giao</div>';
}
const columns = {
  overview:[["Tháng","key",month],["Tổng đơn","orders"],["Đã giao","done"],["Đã hủy","canceled"],
    ["Doanh số (BRL)","sales",v=>num(v,2)],["Giá trị TB (BRL)","average",v=>num(v,2)],["Giao trễ","rate",pct]],
  shipping:[["Bang","key",String],["Đã giao","done"],["Đủ ngày","measured"],["Giao trễ","late"],["Tỷ lệ trễ","rate",pct]],
  category:[["Danh mục","key",title],["Sản phẩm","units"],["Đơn đã giao","orders"],["Doanh số (BRL)","sales",v=>num(v,2)]]
};
function table(rows){
  const cols=columns[page], key=cols[order][1], q=$("search").value.trim().toLowerCase();
  if(page==="category" && q) rows=rows.filter(r=>(r.key+" "+title(r.key)).toLowerCase().includes(q));
  rows=[...rows].sort((a,b)=>{
    if(a[key]==null || b[key]==null) return Number(a[key]==null)-Number(b[key]==null);
    const compare=key==="key"?title(a.key).localeCompare(title(b.key),"vi"):a[key]-b[key];
    return compare*direction;
  });
  $("rowCount").textContent=rows.length+" "+({overview:"tháng",shipping:"bang",category:"nhóm"})[page];
  $("tableTitle").textContent=({overview:"Chi tiết theo tháng",shipping:"Hiệu suất giao hàng",category:"Chi tiết danh mục"})[page];
  $("tableNote").textContent=({overview:"Theo tháng đặt hàng · Chỉ hiển thị tháng có đơn",
    shipping:"Mẫu số chỉ gồm đơn đã giao có đủ ngày nhận và ngày hẹn",
    category:"Một đơn có thể thuộc nhiều nhóm. Không cộng số đơn giữa các nhóm."})[page];
  $("columns").innerHTML="<tr>"+cols.map(([label],i)=>
    `<th scope="col" aria-sort="${i===order?(direction>0?'ascending':'descending'):'none'}"><button data-col="${i}">${label} ${i===order?(direction>0?'↑':'↓'):'↕'}</button></th>`).join("")+"</tr>";
  $("rows").innerHTML=rows.map(r=>"<tr>"+cols.map(([,k,fmt])=>"<td>"+safe((fmt||num)(r[k]))+"</td>").join("")+"</tr>").join("")||
    `<tr><td colspan="${cols.length}">Không có dòng phù hợp</td></tr>`;
  $("download").disabled=!rows.length;
  exported=[cols.map(c=>c[0]),...rows.map(r=>cols.map(([,k])=>k==="rate"||k==="average"?r[k]?.toFixed(2)??"":r[k]))];
}
function render(){
  const start=$("start").value,end=$("end").value,state=$("state").value;
  const match=([m,s])=>m>=start && m<=end && (!state || s===state);
  const rows=dataset.sales.filter(match);
  const cats=group(dataset.categories.filter(match),2,true);
  const regions=group(rows,1), shipping=page==="shipping";
  const total=group(rows,-1)[0]||{orders:0,done:0,measured:0,late:0,sales:0};
  chartData=group(rows,0);
  $("heading").textContent=({overview:"Tổng quan kinh doanh",shipping:"Tình hình giao hàng",category:"Phân tích danh mục"})[page];
  $("summary").textContent=month(start)+" – "+month(end)+"   ·   "+(state?"Bang "+state:"Toàn Brazil")+"   ·   "+num(total.orders)+" đơn hàng";
  document.querySelectorAll("nav button").forEach(b=>{
    if(b.dataset.page===page) b.setAttribute("aria-current","page"); else b.removeAttribute("aria-current");
  });
  cards(total,chartData);
  $("unit").textContent=({sales:"Doanh số hàng đã giao · BRL",orders:"Tổng số đơn đặt · Đơn",rate:"Tỷ lệ giao trễ · %",late:"Đơn giao trễ · Đơn"})[metric];
  $("metric").innerHTML=(shipping?[["rate","Tỷ lệ trễ"],["late","Đơn trễ"]]:[["sales","Doanh số"],["orders","Đơn hàng"]]).map(
    ([k,label])=>`<button data-key="${k}" aria-pressed="${metric===k}">${label}</button>`).join("");
  $("searchBox").hidden=page!=="category";
  $("more").hidden=page!=="overview";
  $("note").textContent="Có "+num(total.done-total.measured)+" đơn đã giao thiếu ngày bị loại khỏi tỷ lệ trễ. Dấu — nghĩa là không đủ dữ liệu.";
  rank(shipping?regions:cats,shipping);
  plot();
  table(page==="overview"?chartData:shipping?regions:cats);
}
function switchPage(next){
  page=next;metric=page==="shipping"?"rate":"sales";order=page==="overview"?0:3;direction=-1;
  $("search").value="";render();
}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>switchPage(b.dataset.page));
$("columns").onclick=e=>{
  const button=e.target.closest("button");if(!button) return;
  const i=Number(button.dataset.col);
  direction=order===i?-direction:(i===0?1:-1);order=i;render();
  $("columns").querySelectorAll("button")[i].focus({preventScroll:true});
};
$("metric").onclick=e=>{if(e.target.dataset.key){metric=e.target.dataset.key;render();}};
$("more").onclick=()=>{switchPage("category");$("search").focus();};
$("start").onchange=()=>{if($("start").value>$("end").value) $("end").value=$("start").value;render();};
$("end").onchange=()=>{if($("start").value>$("end").value) $("start").value=$("end").value;render();};
$("state").onchange=$("search").oninput=render;
$("reset").onclick=()=>{
  $("start").value=months[0];$("end").value=months.at(-1);$("state").value="";
  switchPage(page);
};
function csvCell(v){
  const text=String(v);
  return '"'+(/^[=+@\-\t\r]/.test(text)?"'":"")+text.replaceAll('"','""')+'"';
}
$("download").onclick=()=>{
  const csv="\uFEFF"+exported.map(row=>row.map(csvCell).join(",")).join("\r\n");
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8;"}));
  a.download=["RetailFlow",page,$("state").value||"BR",$("start").value,$("end").value].join("_")+".csv";
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
render();
new ResizeObserver(plot).observe($("chart"));
