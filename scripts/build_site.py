# -*- coding: utf-8 -*-
import json, argparse
import wardconfig as wc
_ap = argparse.ArgumentParser(description="Embed a ward's map_data.json into a bilingual Leaflet page")
_ap.add_argument("--ward", default="nakagyo")
WARD = _ap.parse_args().ward
P = wc.paths(WARD)
data = P["map_data"].read_text(encoding="utf-8")
# junior-high districts are an optional second "level" toggled on the same page
_jhs = P["map_data_jhs"]
has_jhs = _jhs.exists()
data_jhs = _jhs.read_text(encoding="utf-8") if has_jhs else data

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kyoto Elementary School Districts</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
  integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin=""/>
<style>
  :root{--sidebar:352px}
  *{box-sizing:border-box}
  html,body{height:100%;margin:0;font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN",Meiryo,system-ui,sans-serif}
  #app{display:flex;height:100vh;width:100vw;overflow:hidden}
  #sidebar{width:var(--sidebar);min-width:var(--sidebar);height:100%;overflow-y:auto;background:#fafafa;border-right:1px solid #ddd;padding:14px 14px 50px}
  #map{flex:1;height:100%;background:#eef}
  h1{font-size:17px;margin:0 0 2px}
  .sub{font-size:12px;color:#555;margin:0 0 10px;line-height:1.55}
  .stat{font-size:12px;color:#333;background:#fff;border:1px solid #e3e3e3;border-radius:8px;padding:8px 10px;margin-bottom:10px;line-height:1.6}
  .search{width:100%;padding:8px 10px;font-size:14px;border:1px solid #ccc;border-radius:8px;margin-bottom:5px}
  .searchhint{font-size:11px;color:#999;margin:0 0 10px}
  h2{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#666;margin:10px 0 6px}
  .toggles{display:flex;gap:6px;margin-bottom:8px;flex-wrap:wrap}
  .toggles button{flex:1 1 46%;font-size:11px;padding:6px;border:1px solid #ccc;background:#fff;border-radius:6px;cursor:pointer}
  .toggles button:hover{background:#eef3ff}
  .toggles button.on{background:#dde9ff;border-color:#9ab8ff}
  .school{display:flex;align-items:center;gap:9px;padding:5px 7px;border-radius:7px;cursor:pointer;user-select:none}
  .school:hover{background:#eee}.school.off{opacity:.32}
  .sw{width:15px;height:15px;border-radius:3px;flex:none;border:1px solid rgba(0,0,0,.4)}
  .school .nm{font-size:13px;font-weight:600;line-height:1.15}.school .rj{font-size:10px;color:#888}
  .school .ct{margin-left:auto;font-size:11px;color:#555;background:#ececec;border-radius:10px;padding:1px 7px;white-space:nowrap}
  .results{margin-top:8px}
  .resitem{font-size:12.5px;padding:6px 7px;border-bottom:1px solid #eee;cursor:pointer;line-height:1.45}
  .resitem:hover{background:#eef5ff}
  .resitem .rt{font-weight:600}.resitem .rr{color:#999;font-size:11px;margin-left:5px}
  .rb{display:inline-block;font-size:10px;color:#fff;border-radius:4px;padding:1px 5px;margin-top:2px}
  .splitbox{background:#fff;border:1px solid #ead9a0;border-radius:8px;padding:7px 9px;margin-bottom:6px}
  .splititem{font-size:12px;padding:4px 2px;border-bottom:1px dotted #eee;cursor:pointer;line-height:1.4}
  .splititem:hover{background:#fff8e6}
  .splititem .tag{font-size:9.5px;color:#fff;border-radius:3px;padding:0 4px;margin-left:4px}
  .foot{font-size:10px;color:#999;margin-top:14px;line-height:1.6}.foot b{color:#777}
  .leaflet-tooltip.dlbl{background:rgba(255,255,255,.86);border:2px solid;border-radius:7px;font-weight:800;font-size:13px;color:#222;padding:2px 8px;box-shadow:0 1px 5px rgba(0,0,0,.25);white-space:nowrap}
  .leaflet-tooltip.tlbl{background:none;border:none;box-shadow:none;color:#222;font-size:10.5px;font-weight:600;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff,0 0 3px #fff;padding:0}
  .leaflet-popup-content{font-size:13px;line-height:1.5;margin:10px 12px}
  .pt{font-size:16px;font-weight:700}.pr{color:#999;font-size:11px}
  .pmeta{font-size:11px;color:#666;margin:3px 0 5px}
  .pi{border-top:1px solid #eee;padding-top:5px;margin-top:5px}
  .pbadge{display:inline-block;font-size:11px;color:#fff;border-radius:4px;padding:1px 6px;font-weight:600}
  .pcross{font-size:11px;color:#666}.pvar{color:#c0392b;font-size:11px}
  .psplit{background:#fff8e6;border:1px solid #ead9a0;border-radius:6px;padding:6px 8px;margin:4px 0;font-size:12px;line-height:1.5}
  .psplit b{color:#9a7b16}.psplit .boe{color:#c0392b;font-size:11px}
  .levelctl{display:flex;margin:0 0 10px;border:1px solid #b9c4d6;border-radius:8px;overflow:hidden}
  .levelctl button{flex:1;border:none;background:#fff;color:#334;padding:7px 6px;font-size:12.5px;font-weight:600;cursor:pointer}
  .levelctl button+button{border-left:1px solid #b9c4d6}
  .levelctl button:hover{background:#eef3ff}
  .levelctl button.on{background:#2a6fdb;color:#fff}
  .langctl{display:flex;border-radius:6px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.3);font-size:12px}
  .langctl button{border:none;background:#fff;color:#333;padding:5px 10px;cursor:pointer;font-weight:600}
  .langctl button.on{background:#2a6fdb;color:#fff}
  @media (max-width:760px){#app{flex-direction:column}#sidebar{width:100%;min-width:0;max-height:46vh;border-right:none;border-bottom:1px solid #ddd}#map{height:54vh}}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute"><defs id="hatchdefs"></defs></svg>
<div id="app">
  <div id="sidebar">
    <h1 id="title"></h1>
    <p class="sub" id="sub"></p>
    <div class="levelctl" id="levelctl">
      <button data-lv="elem" class="on"></button>
      <button data-lv="jhs"></button>
    </div>
    <div class="stat" id="stat"></div>
    <input class="search" id="search" autocomplete="off">
    <p class="searchhint" id="searchhint"></p>
    <h2 id="schoolsH"></h2>
    <div class="toggles">
      <button id="allon"></button>
      <button id="boundaries" class="on"></button>
      <button id="labels" class="on"></button>
      <button id="townlabels"></button>
    </div>
    <div id="schoollist"></div>
    <h2 id="splitH"></h2>
    <div class="splitbox" id="splitbox"></div>
    <div class="results" id="results"></div>
    <p class="foot" id="foot"></p>
  </div>
  <div id="map"></div>
</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
  integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<script>
const DATA_ELEM = __DATA__, DATA_JHS = __DATA_JHS__, HAS_JHS = __HAS_JHS__;
let level='elem', DATA=DATA_ELEM;
let COLORS=DATA.colors, ROMAJI=DATA.romaji, ORDER=DATA.order;
const esc=s=>(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const idx=s=>ORDER.indexOf(s);
let lang='en';

// ---- i18n ----
const numEN={'一':'1','二':'2','三':'3','四':'4','五':'5','六':'6','七':'7','八':'8'};
function enName(es){ return es.startsWith('朱雀第') ? ('Suzaku '+(numEN[es.slice(3)]||es.slice(3))) : ROMAJI[es]; }
// current-level kanji name: elem→"御所南小", jhs→"京都御池中"; 小中一貫校 (…小中)→"…学校"
function jaName(es){ return es.endsWith('小中') ? es+'学校' : es+(level==='elem'?'小':'中'); }
// fixed-level kanji names for popups (elementary always 小, junior high always 中)
function elemName(e){ return e.endsWith('小中') ? e+'学校' : e+'小'; }
function jhsName(j){ return j.endsWith('小中') ? j+'学校' : j+'中'; }
// district label (current level): JA "御所南小" / EN via enName
function schName(es){ return lang==='ja' ? jaName(es) : (enName(es)||es); }
function schSub(es){ return lang==='ja' ? (enName(es)||es) : jaName(es); }
const COND_EN={'ＪＲ山陰線以北':'N of JR San’in Line','ＪＲ山陰線以南':'S of JR San’in Line',
  'ＪＲ山陰線以西':'W of JR San’in Line','ＪＲ山陰線以東':'E of JR San’in Line',
  '西大路通以東':'E of Nishiōji St.','西大路通以西':'W of Nishiōji St.'};
function condTxt(c){ return lang==='ja' ? c : (COND_EN[c]||c); }
function rangeTxt(s){ return lang==='ja' ? s :
  s.replace(/番地/g,'').replace(/〜/g,'–').replace(/・/g,', ').replace(/左記以外/g,'others')
   .replace(/（/g,' (').replace(/）/g,')').trim(); }
const T={
 ja:{
  title:()=>DATA.ward_ja+' '+(level==='elem'?'小学校':'中学校')+'通学区域マップ',
  sub:()=>'京都市'+DATA.ward_ja+' — 各町を<b>'+(level==='elem'?'小学校':'中学校')+'の通学区域</b>で色分け。複数校にまたがる町は<b>ストライプ ⚠</b>。学校をクリックで絞り込み、町をクリックで詳細。',
  searchPh:'町名・よみ・学校で検索…',
  searchHint:'例:「亀屋町」「かめや」「高倉」「Takakura」',
  lvElem:'小学校', lvJhs:'中学校',
  schoolsH:()=>level==='elem'?'小学校':'中学校', allon:'全学区', boundaries:'学区の境界', labels:'学校名', townlabels:'町名',
  splitH:'⚠ 分割される町',
  stat:(n,s,sp,pop)=>`町ポリゴン <b>${n}</b> ・ ${level==='elem'?'小学校':'中学校'} <b>${s}</b> ・ 分割町 <b>${sp}</b> ・ 人口 約<b>${pop}</b>（2020国勢調査）`,
  ct:(c,p)=>`${c} 町 ・ ${p}人`,
  kindGeo:'(JR/西大路)', kindLot:'(番地)',
  moto:'旧学区', pop:'人口', hh:'世帯', jhs:'中学', sep:'・',
  splitTitle:'⚠ この町は学校区が分かれています',
  ruleBoeLot:'番地別の境界は非公表です。京都市教育委員会 調査課 ☎075-334-9222 へご確認ください。',
  ruleSrc:s=>(s==='street'?'※通り基準。':'出典: ホームメイト等の集計。')+'番地境界は非公表のため、正確には京都市教委 調査課 ☎075-334-9222 で要確認。',
  ruleLotFallback:sc=>`番地（地番）により <b>${sc.map(jaName).join('／')}</b> に分かれます。`,
  foot:`<b>通学区域:</b> 京都市教育委員会「通学区域 町名一覧（中京区・令和2年10月1日現在）」（提供PDF。現行版。御所東小=2018年開校、朱雀第五小=1943年廃止を反映）。<br>
   <b>町界:</b> e-Stat 令和2年国勢調査 町丁・字等別境界データ（総務省統計局）／京都市統計ポータル、Shapelyで結合（政府標準利用規約・CC BY）。<br>
   <b>方針:</b> 京都市はGIS境界を公開せず、国土数値情報A27に京都市データが無いため、公式PDFの割当を国勢調査の町界に重ねて作成。gaccomの地図は推計（再利用不可）のため不使用。<br>
   <b>分割:</b> JR山陰線・西大路通の分割はPDFの基準。番地別の分割は非公表のため、具体の番地は教育委員会 調査課（☎075-334-9222）へ。<br>
   <b>灰色の区域:</b> 現行校区に確実に対応づけできなかった国勢統計区（主に旧京北町など）。<br>
   <b>地図タイル:</b> © OpenStreetMap contributors, © CARTO.`,
 },
 en:{
  title:()=>DATA.ward_en+(level==='elem'?' Elementary':' Junior-High')+' School Districts',
  sub:()=>DATA.ward_en+', Kyoto — every town shaded by its <b>'+(level==='elem'?'elementary':'junior-high')+'-school district</b>. Towns split between schools are <b>striped ⚠</b>. Click a school to isolate; click a town for details.',
  searchPh:'Search town, reading, or school…',
  searchHint:'e.g. “Kameya-chō”, “kameya”, “Takakura”, “Suzaku 8”',
  lvElem:'Elementary', lvJhs:'Junior high',
  schoolsH:()=>level==='elem'?'Elementary schools':'Junior-high districts', allon:'All schools', boundaries:'District outlines', labels:'School labels', townlabels:'Town names',
  splitH:'⚠ Split towns',
  stat:(n,s,sp,pop)=>`<b>${n}</b> town polygons · <b>${s}</b> ${level==='elem'?'schools':'JHS districts'} · <b>${sp}</b> split towns · pop ≈ <b>${pop}</b> (2020 census)`,
  ct:(c,p)=>`${c} towns · ${p}`,
  kindGeo:'(JR/Nishiōji)', kindLot:'(by lot no.)',
  moto:'Former district', pop:'Pop.', hh:'Households', jhs:'JHS', sep:' · ',
  splitTitle:'⚠ This town is split between schools',
  ruleBoeLot:'The lot-level boundary is not published. Confirm a specific lot with the Kyoto City Board of Education ☎075-334-9222.',
  ruleSrc:s=>(s==='street'?'By street line. ':'Source: aggregator data. ')+'Lot boundaries are unpublished — confirm with the Kyoto City Board of Education ☎075-334-9222.',
  ruleLotFallback:sc=>`Splits by lot number between <b>${sc.map(s=>enName(s)||s).join(' / ')}</b>.`,
  foot:`<b>School assignments:</b> Kyoto City Board of Education “School-district town list (Nakagyō-ku, 1 Oct 2020)” — the supplied PDF; still current (Gosho-higashi opened 2018; Suzaku 5 closed 1943).<br>
   <b>Town boundaries:</b> e-Stat 2020 Census town/chō boundary data (Statistics Bureau) via the Kyoto City portal, dissolved with Shapely (Gov. Standard Terms / CC BY).<br>
   <b>Why built this way:</b> Kyoto City publishes no GIS boundary file and 国土数値情報 A27 has no Kyoto-City data, so towns are shaded by the official PDF over census geometry. gaccom’s map is an estimate (reuse not licensed) and was not used.<br>
   <b>Splits:</b> JR San’in Line / Nishiōji St. splits use the PDF rule; lot-number splits are not published — the Board of Education (☎075-334-9222) gives the exact assignment for a specific lot.<br>
   <b>Grey areas:</b> census units that could not be confidently matched to a current school
   district (mainly the former Keihoku town area in Ukyō).<br>
   <b>Map tiles:</b> © OpenStreetMap contributors, © CARTO.`,
 }
};
const t=()=>T[lang];

// ---- hatch patterns ----
const hatchSeen={};
function ensureHatch(a,b){
  const i=Math.min(idx(a),idx(b)), j=Math.max(idx(a),idx(b)), key=level+'_'+i+'_'+j;
  if(hatchSeen[key])return key;
  document.getElementById('hatchdefs').insertAdjacentHTML('beforeend',
    `<pattern id="hatch_${key}" patternUnits="userSpaceOnUse" width="10" height="10" patternTransform="rotate(45)">`+
    `<rect width="10" height="10" fill="${COLORS[ORDER[i]]}"/><rect width="5" height="10" fill="${COLORS[ORDER[j]]}"/></pattern>`);
  hatchSeen[key]=1; return key;
}

const map=L.map('map',{zoomControl:true,preferCanvas:true});
const positron=L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
  {maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'}).addTo(map);
const osm=L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  {maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'});
L.control.layers({'CARTO Light':positron,'OpenStreetMap':osm},null,{position:'bottomright'}).addTo(map);

// language toggle (right side)
const LangCtl=L.Control.extend({options:{position:'topright'},onAdd:function(){
  const d=L.DomUtil.create('div','langctl');
  d.innerHTML=`<button data-l="ja">日本語</button><button data-l="en">EN</button>`;
  L.DomEvent.disableClickPropagation(d); L.DomEvent.disableScrollPropagation(d);
  d.querySelectorAll('button').forEach(btn=>btn.onclick=()=>setLang(btn.dataset.l));
  return d;}});
map.addControl(new LangCtl());

const b=DATA.bounds;
map.fitBounds([[b[1],b[0]],[b[3],b[2]]]);
let active=new Set(ORDER);
let showTownLabels=false;

function ruleHTML(sp){
  if(sp.kind==='geo' && sp.parts.length)
    return sp.parts.map(p=>`${esc(condTxt(p.cond))} → <b>${esc(schName(p.elem))}</b>`).join('<br>');
  const lr=sp.lotrule;
  if(lr && lr.rule && lr.rule.length)
    return lr.rule.map(r=>`${esc(rangeTxt(r[0]))} → <b>${esc(schName(r[1]))}</b>`).join('<br>')
           +`<br><span class="boe">${t().ruleSrc(lr.conf)}</span>`;
  return t().ruleLotFallback(sp.schools)+`<br><span class="boe">${t().ruleBoeLot}</span>`;
}
function popupHTML(p){
  const tt=t();
  let h=`<div class="pt">${esc(p.town)}${p.split?' ⚠':''}</div><div class="pr">${esc(p.reading)}</div>`+
        `<div class="pmeta">${tt.moto}: ${esc(p.moto)}${tt.sep}${tt.pop} ${p.pop}${tt.sep}${tt.hh} ${p.hh}</div>`;
  if(p.split)
    h+=`<div class="psplit"><b>${tt.splitTitle}</b><br>${ruleHTML(p.split)}</div>`;
  const seen=new Set();
  for(const ins of p.instances){
    const k=ins.elem+'|'+ins.cross+'|'+ins.cond; if(seen.has(k))continue; seen.add(k);
    // elementary (小) always shown; junior high (中) too — active level's badge is coloured, the other grey
    const ec=level==='elem'?(COLORS[ins.elem]||'#888'):'#b0b0b0';
    const jc=level==='jhs' ?(COLORS[ins.jhs] ||'#888'):'#b0b0b0';
    h+=`<div class="pi"><span class="pbadge" style="background:${ec}">${esc(elemName(ins.elem))}</span>`;
    if(ins.jhs && jhsName(ins.jhs)!==elemName(ins.elem))
      h+=` <span class="pbadge" style="background:${jc}">${esc(jhsName(ins.jhs))}</span>`;
    if(ins.cross)h+=`<br><span class="pcross">【${esc(ins.cross)}】</span>`;
    if(ins.cond)h+=`<br><span class="pcross">${esc(condTxt(ins.cond))}</span>`;
    h+=`</div>`;
  }
  return h;
}

// solid town layer
function townStyle(f){const es=f.properties.es;
  if(!(es in COLORS)) return {color:'#fff',weight:.5,opacity:.4,fillColor:'#b0b0b0',fillOpacity:.35}; // unmatched census town
  const on=active.has(es);
  return {color:'#ffffff',weight:.7,opacity:on?.9:.15,fillColor:COLORS[es],fillOpacity:on?.62:.05};}
const townLayer=L.geoJSON(DATA.townFC,{style:townStyle,onEachFeature:(f,l)=>{
  l.bindPopup(()=>popupHTML(f.properties),{maxWidth:300});
  l.on('mouseover',()=>{if(active.has(f.properties.es))l.setStyle({weight:2,color:'#222',fillOpacity:.8});});
  l.on('mouseout',()=>townLayer.resetStyle(l));
}}).addTo(map);

// hatched split layer
const svgRenderer=L.svg();
DATA.splitFC.features.forEach(f=>ensureHatch(f.properties.split.schools[0],f.properties.split.schools[1]));
function splitVisible(p){return p.split.schools.some(s=>active.has(s));}
function splitStyle(f){const p=f.properties,on=splitVisible(p);
  const i=Math.min(idx(p.split.schools[0]),idx(p.split.schools[1])),j=Math.max(idx(p.split.schools[0]),idx(p.split.schools[1]));
  return {renderer:svgRenderer,color:'#333',weight:1.4,dashArray:'4 2',opacity:on?1:.2,
          fillColor:'url(#hatch_'+level+'_'+i+'_'+j+')',fillOpacity:on?.95:.15};}
const splitLayer=L.geoJSON(DATA.splitFC,{renderer:svgRenderer,style:splitStyle,onEachFeature:(f,l)=>{
  l.bindPopup(()=>popupHTML(f.properties),{maxWidth:300});
  l.bindTooltip(f.properties.town+' ⚠',{direction:'top'});
}}).addTo(map);

// dissolved district outlines + school labels
const boundaryLayer=L.geoJSON(DATA.districtFC,{
  style:f=>({color:f.properties.color,weight:2.6,opacity:.9,fill:false}),interactive:false}).addTo(map);
const labelLayer=L.layerGroup().addTo(map);
function buildLabels(){
  labelLayer.clearLayers();
  for(const f of DATA.districtFC.features){const p=f.properties; if(!active.has(p.es))continue;
    const m=L.marker([p.clat,p.clon],{icon:L.divIcon({className:'',html:''}),interactive:false,keyboard:false}).addTo(labelLayer);
    m.bindTooltip(schName(p.es),{permanent:true,direction:'center',className:'dlbl'});
    m.on('add',()=>{const e=m.getTooltip().getElement();if(e)e.style.borderColor=p.color;});}
}
const townLabelLayer=L.layerGroup();
function buildTownLabels(){
  townLabelLayer.clearLayers();
  for(const f of DATA.townFC.features.concat(DATA.splitFC.features)){
    const p=f.properties; const vis=p.split?splitVisible(p):active.has(p.es); if(!vis)continue;
    const m=L.marker([p.clat,p.clon],{icon:L.divIcon({className:'',html:''}),interactive:false,keyboard:false});
    m.bindTooltip(p.town,{permanent:true,direction:'center',className:'tlbl'}); townLabelLayer.addLayer(m);}
}

function restyle(){townLayer.setStyle(townStyle);splitLayer.setStyle(splitStyle);}
function openTown(town,moto){let done=false;
  [splitLayer,townLayer].forEach(L0=>L0.eachLayer(ly=>{
    if(done||!ly.feature)return; const pp=ly.feature.properties;
    if(pp.town===town && (moto===undefined||pp.moto===undefined||pp.moto===moto)){ly.openPopup();done=true;}}));}

function buildSidebar(){
  const tt=t(); const totpop=Object.values(DATA.pop).reduce((a,c)=>a+c,0);
  document.getElementById('stat').innerHTML=tt.stat(DATA.n_town_polys,ORDER.length,DATA.splitTowns.length,totpop.toLocaleString());
  const list=document.getElementById('schoollist');list.innerHTML='';
  for(const s of ORDER){
    const row=document.createElement('div');row.className='school';row.dataset.s=s;
    if(!active.has(s))row.classList.add('off');
    row.innerHTML=`<span class="sw" style="background:${COLORS[s]}"></span>`+
      `<div><div class="nm">${schName(s)}</div><div class="rj">${schSub(s)}</div></div>`+
      `<span class="ct">${tt.ct(DATA.counts[s],DATA.pop[s].toLocaleString())}</span>`;
    row.onclick=()=>{
      if(active.size===1&&active.has(s)){active.clear();ORDER.forEach(x=>active.add(x));}
      else{active.clear();active.add(s);}
      syncUI();
      const df=DATA.districtFC.features.find(f=>f.properties.es===s);
      if(active.size===1&&df){const l=L.geoJSON(df);map.fitBounds(l.getBounds().pad(.05));}
      else{map.fitBounds([[b[1],b[0]],[b[3],b[2]]]);}
    };
    list.appendChild(row);
  }
  const sb=document.getElementById('splitbox');sb.innerHTML='';
  const stowns=DATA.splitTowns.slice().sort((a,b)=>a.kind.localeCompare(b.kind)||a.town.localeCompare(b.town));
  for(const ti of stowns){
    const d=document.createElement('div');d.className='splititem';
    const badges=ti.schools.map(s=>`<span class="tag" style="background:${COLORS[s]}">${lang==='ja'?s:numEN[s.slice(3)]?('S'+numEN[s.slice(3)]):(enName(s)||s)}</span>`).join('');
    const kindlbl=ti.kind==='geo'?`<span style="color:#888;font-size:10px">${tt.kindGeo}</span>`:`<span style="color:#c0392b;font-size:10px">${tt.kindLot}</span>`;
    d.innerHTML=`${esc(ti.town)} ${badges} ${kindlbl}`;
    d.onclick=()=>{map.setView([ti.clat,ti.clon],17); openTown(ti.town);};
    sb.appendChild(d);
  }
}
function syncUI(){
  document.querySelectorAll('.school').forEach(r=>r.classList.toggle('off',!active.has(r.dataset.s)));
  restyle();buildLabels();if(showTownLabels)buildTownLabels();
}

document.getElementById('allon').onclick=()=>{active.clear();ORDER.forEach(s=>active.add(s));syncUI();map.fitBounds([[b[1],b[0]],[b[3],b[2]]]);};
function tgl(id,layer){const btn=document.getElementById(id);btn.onclick=()=>{const on=btn.classList.toggle('on');if(on)layer.addTo(map);else map.removeLayer(layer);};}
tgl('boundaries',boundaryLayer);tgl('labels',labelLayer);
document.getElementById('townlabels').onclick=()=>{const btn=document.getElementById('townlabels');showTownLabels=btn.classList.toggle('on');
  if(showTownLabels){buildTownLabels();townLabelLayer.addTo(map);}else map.removeLayer(townLabelLayer);};

document.getElementById('search').addEventListener('input',buildResults);
function buildResults(){
  const q=document.getElementById('search').value.trim().toLowerCase();
  const box=document.getElementById('results');box.innerHTML='';
  if(!q)return;
  const all=DATA.townFC.features.concat(DATA.splitFC.features);
  const out=[];const seen=new Set();
  for(const f of all){const p=f.properties;
    const schs=p.split?p.split.schools:[p.es];
    const hay=(p.town+' '+p.reading+' '+schs.join(' ')+' '+schs.map(s=>ROMAJI[s]+' '+enName(s)).join(' ')+' '+p.moto).toLowerCase();
    if(hay.includes(q)){const key=p.town+p.moto;if(!seen.has(key)){seen.add(key);out.push(f);}}
    if(out.length>=60)break;
  }
  for(const f of out){const p=f.properties;const d=document.createElement('div');d.className='resitem';
    const schs=p.split?p.split.schools:[p.es];
    const badges=schs.map(s=>`<span class="rb" style="background:${COLORS[s]}">${schName(s)}</span>`).join(' ');
    d.innerHTML=`<span class="rt">${esc(p.town)}${p.split?' ⚠':''}</span><span class="rr">${esc(p.reading)}</span>`+
      ` <span style="font-size:10px;color:#aaa">${esc(p.moto)}</span><br>${badges}`;
    d.onclick=()=>{const l=L.geoJSON(f);map.fitBounds(l.getBounds().pad(.6));openTown(p.town,p.moto);};
    box.appendChild(d);
  }
}

function setLang(l){
  lang=l; const tt=t();
  document.documentElement.lang=l;
  document.getElementById('title').textContent=tt.title(); document.title=tt.title();
  document.getElementById('sub').innerHTML=tt.sub();
  document.getElementById('search').placeholder=tt.searchPh;
  document.getElementById('searchhint').textContent=tt.searchHint;
  document.getElementById('schoolsH').textContent=tt.schoolsH();
  document.querySelector('.levelctl button[data-lv="elem"]').textContent=tt.lvElem;
  document.querySelector('.levelctl button[data-lv="jhs"]').textContent=tt.lvJhs;
  document.getElementById('splitH').textContent=tt.splitH;
  document.getElementById('allon').textContent=tt.allon;
  document.getElementById('boundaries').textContent=tt.boundaries;
  document.getElementById('labels').textContent=tt.labels;
  document.getElementById('townlabels').textContent=tt.townlabels;
  document.getElementById('foot').innerHTML=tt.foot;
  document.querySelectorAll('.langctl button').forEach(btn=>btn.classList.toggle('on',btn.dataset.l===l));
  buildSidebar(); buildLabels(); if(showTownLabels)buildTownLabels(); buildResults();
  map.closePopup();
}

// ---- elementary ⟷ junior-high level toggle ----
function switchLevel(lvl){
  if(lvl===level || (lvl==='jhs' && !HAS_JHS)) return;
  level=lvl; DATA = level==='elem'?DATA_ELEM:DATA_JHS;
  COLORS=DATA.colors; ROMAJI=DATA.romaji; ORDER=DATA.order; active=new Set(ORDER);
  townLayer.clearLayers(); townLayer.addData(DATA.townFC);
  DATA.splitFC.features.forEach(f=>ensureHatch(f.properties.split.schools[0],f.properties.split.schools[1]));
  splitLayer.clearLayers(); splitLayer.addData(DATA.splitFC);
  boundaryLayer.clearLayers(); boundaryLayer.addData(DATA.districtFC);
  document.querySelectorAll('.levelctl button').forEach(x=>x.classList.toggle('on',x.dataset.lv===level));
  document.getElementById('search').value='';
  setLang(lang); restyle();
  map.fitBounds([[b[1],b[0]],[b[3],b[2]]]);
}
document.querySelectorAll('.levelctl button').forEach(btn=>btn.onclick=()=>switchLevel(btn.dataset.lv));
if(!HAS_JHS) document.getElementById('levelctl').style.display='none';

setLang(lang);
function fitAll(){map.invalidateSize();map.fitBounds([[b[1],b[0]],[b[3],b[2]]]);}
window.addEventListener('load',()=>setTimeout(fitAll,150));
setTimeout(fitAll,300);
</script>
</body>
</html>
"""
out = (TEMPLATE.replace("__DATA_JHS__", data_jhs)
               .replace("__HAS_JHS__", "true" if has_jhs else "false")
               .replace("__DATA__", data))
P["site"].parent.mkdir(parents=True, exist_ok=True)
P["site"].write_text(out, encoding="utf-8")
dst = P["site"]
print("wrote", dst, round(len(out)/1024,1), "KB")
