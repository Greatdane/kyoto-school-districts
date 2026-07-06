# -*- coding: utf-8 -*-
"""Build site/index.html — a city overview map: each of the 11 wards dissolved into one
polygon, coloured by ward, labelled, and clickable through to that ward's detailed map."""
import json
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
import wardconfig as wc

WARD_COLORS = ["#e6194B","#3cb44b","#4363d8","#f58231","#911eb4","#42d4f4",
               "#f032e6","#bfef45","#fabed4","#469990","#9A6324"]

def rnd(o,n=5):
    if isinstance(o,(list,tuple)):
        if o and isinstance(o[0],(int,float)): return [round(o[0],n),round(o[1],n)]
        return [rnd(x,n) for x in o]
    return o

def main():
    wards = wc.wards()
    feats=[]; b=[180,90,-180,-90]
    for i,(slug,cfg) in enumerate(wards.items()):
        mp = wc.ROOT/"data"/"wards"/slug/"map_data.json"
        if not mp.exists(): continue
        d = json.loads(mp.read_text(encoding="utf-8"))
        geoms=[shape(f["geometry"]) for f in d["townFC"]["features"]+d["splitFC"]["features"]]
        u = unary_union(geoms).buffer(0.0006).buffer(-0.0006).simplify(0.0004, preserve_topology=True)
        rp = u.representative_point()
        pop = sum(d["pop"].values()); nsch=len(d["order"]); ntown=d["n_town_polys"]
        mnx,mny,mxx,mxy=u.bounds; b=[min(b[0],mnx),min(b[1],mny),max(b[2],mxx),max(b[3],mxy)]
        feats.append({"type":"Feature","properties":{
            "slug":slug,"name_ja":cfg["name_ja"],"name_en":cfg["name_en"],
            "color":WARD_COLORS[i%len(WARD_COLORS)],"pop":pop,"schools":nsch,"towns":ntown,
            "clat":round(rp.y,6),"clon":round(rp.x,6)},"geometry":rnd(mapping(u))})
    fc={"type":"FeatureCollection","features":feats}
    total_pop=sum(f["properties"]["pop"] for f in feats)
    total_town=sum(f["properties"]["towns"] for f in feats)
    reg=wc.registry(); nsch=len(reg["schools"])
    html=TEMPLATE.replace("__FC__", json.dumps(fc,ensure_ascii=False,separators=(",",":")))\
                 .replace("__BOUNDS__", json.dumps([round(x,5) for x in b]))\
                 .replace("__NWARD__",str(len(feats))).replace("__NSCH__",str(nsch))\
                 .replace("__NTOWN__",str(total_town)).replace("__POP__",f"{total_pop:,}")
    (wc.ROOT/"site"/"index.html").write_text(html,encoding="utf-8")
    print(f"wrote site/index.html — overview of {len(feats)} wards, {nsch} schools, {total_town} towns")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kyoto Elementary School Districts</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
  integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin=""/>
<style>
  :root{--sidebar:320px}
  *{box-sizing:border-box}
  html,body{height:100%;margin:0;font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans",Meiryo,system-ui,sans-serif}
  #app{display:flex;height:100vh;width:100vw;overflow:hidden}
  #side{width:var(--sidebar);min-width:var(--sidebar);height:100%;overflow-y:auto;background:#fafafa;border-right:1px solid #ddd;padding:16px 16px 40px}
  #map{flex:1;height:100%;background:#eef}
  h1{font-size:18px;margin:0 0 3px} .sub{font-size:12px;color:#666;margin:0 0 12px;line-height:1.5}
  .stat{font-size:12px;color:#333;background:#fff;border:1px solid #e3e3e3;border-radius:8px;padding:8px 10px;margin-bottom:12px;line-height:1.6}
  h2{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#777;margin:8px 0 6px}
  .wl{display:flex;align-items:center;gap:9px;padding:6px 8px;border-radius:7px;cursor:pointer;text-decoration:none;color:#222}
  .wl:hover{background:#eef3ff} .sw{width:14px;height:14px;border-radius:3px;flex:none;border:1px solid rgba(0,0,0,.35)}
  .wl .nm{font-size:14px;font-weight:600} .wl .en{font-size:10.5px;color:#888;margin-left:auto}
  .foot{font-size:10px;color:#999;margin-top:16px;line-height:1.6}
  .leaflet-tooltip.wlbl{background:rgba(255,255,255,.85);border:1.5px solid #666;border-radius:6px;font-weight:700;font-size:13px;color:#222;padding:1px 7px;box-shadow:0 1px 3px rgba(0,0,0,.2)}
  .langctl{display:flex;border-radius:6px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.3);font-size:12px}
  .langctl button{border:none;background:#fff;color:#333;padding:5px 10px;cursor:pointer;font-weight:600}
  .langctl button.on{background:#2a6fdb;color:#fff}
  @media (max-width:760px){#app{flex-direction:column}#side{width:100%;min-width:0;max-height:44vh;border-right:none;border-bottom:1px solid #ddd}#map{height:56vh}}
</style></head>
<body>
<div id="app">
  <div id="side">
    <h1 id="h1"></h1>
    <p class="sub" id="sub"></p>
    <div class="stat" id="stat"></div>
    <h2 id="wh"></h2>
    <div id="wardlist"></div>
    <p class="foot" id="foot"></p>
  </div>
  <div id="map"></div>
</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
  integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<script>
const FC=__FC__, B=__BOUNDS__;
const T={ja:{h1:'京都市 小学校通学区域マップ',sub:'11行政区を色分け。区をクリックすると、その区の詳細地図（町ごとの小学校区）が開きます。',
   stat:`<b>__NWARD__</b>区 ・ <b>__NSCH__</b>小学校 ・ 約<b>__NTOWN__</b>町 ・ 人口 約<b>__POP__</b>（2020国勢調査）`,
   wh:'行政区',foot:'出典: 京都市教育委員会 通学区域一覧、e-Stat 令和2年国勢調査 境界データ。地図タイル © OpenStreetMap, © CARTO。公式のものではありません。'},
 en:{h1:'Kyoto Elementary School Districts',sub:'All 11 wards, coloured. Click a ward to open its detailed map (each town shaded by its elementary school).',
   stat:`<b>__NWARD__</b> wards · <b>__NSCH__</b> schools · ~<b>__NTOWN__</b> towns · pop ~<b>__POP__</b> (2020 census)`,
   wh:'Wards',foot:'Sources: Kyoto City Board of Education school-district lists; e-Stat 2020 census boundaries. Tiles © OpenStreetMap, © CARTO. Not an official product.'}};
let lang='en';
const map=L.map('map',{zoomControl:true});
const positron=L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'}).addTo(map);
L.control.layers({'CARTO Light':positron,'OpenStreetMap':L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; OpenStreetMap contributors'})},null,{position:'bottomright'}).addTo(map);
map.fitBounds([[B[1],B[0]],[B[3],B[2]]]);
const layer=L.geoJSON(FC,{style:f=>({color:'#fff',weight:1.5,opacity:.9,fillColor:f.properties.color,fillOpacity:.55}),
  onEachFeature:(f,l)=>{const p=f.properties;
    l.on('mouseover',()=>l.setStyle({weight:3,fillOpacity:.7}));
    l.on('mouseout',()=>layer.resetStyle(l));
    l.on('click',()=>{window.location.href=p.slug+'.html';});
    l.bindTooltip('',{permanent:true,direction:'center',className:'wlbl'});
  }}).addTo(map);
const labels=L.layerGroup().addTo(map);
function setLang(l){lang=l;const t=T[l];
  document.getElementById('h1').textContent=t.h1;document.getElementById('sub').textContent=t.sub;
  document.getElementById('stat').innerHTML=t.stat;document.getElementById('wh').textContent=t.wh;
  document.getElementById('foot').textContent=t.foot;document.documentElement.lang=l;document.title=t.h1;
  layer.eachLayer(ly=>{const p=ly.feature.properties;ly.setTooltipContent(l==='ja'?p.name_ja:p.name_en);});
  const list=document.getElementById('wardlist');list.innerHTML='';
  FC.features.slice().sort((a,b)=>a.properties[l==='ja'?'name_ja':'name_en'].localeCompare(b.properties[l==='ja'?'name_ja':'name_en'])).forEach(f=>{
    const p=f.properties;const a=document.createElement('a');a.className='wl';a.href=p.slug+'.html';
    a.innerHTML=`<span class="sw" style="background:${p.color}"></span><span class="nm">${l==='ja'?p.name_ja:p.name_en}</span><span class="en">${l==='ja'?p.name_en:p.name_ja} · ${p.schools}校</span>`;
    list.appendChild(a);});
  document.querySelectorAll('.langctl button').forEach(b=>b.classList.toggle('on',b.dataset.l===l));}
const LangCtl=L.Control.extend({options:{position:'topright'},onAdd:function(){const d=L.DomUtil.create('div','langctl');
  d.innerHTML='<button data-l="ja">日本語</button><button data-l="en">EN</button>';L.DomEvent.disableClickPropagation(d);
  d.querySelectorAll('button').forEach(b=>b.onclick=()=>setLang(b.dataset.l));return d;}});
map.addControl(new LangCtl());
setLang('en');
setTimeout(()=>{map.invalidateSize();map.fitBounds([[B[1],B[0]],[B[3],B[2]]]);},200);
</script></body></html>
"""

if __name__ == "__main__":
    main()
