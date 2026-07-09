# -*- coding: utf-8 -*-
"""Join e-Stat census town polygons (local kyoto-school-districts KML) to the current
elementary-school assignment from the Kyoto BOE PDF. Output GeoJSON town choropleth +
dissolved current-school districts, embedded data for the Leaflet page."""
import glob, re, json, argparse
import xml.etree.ElementTree as ET
from collections import defaultdict, Counter
from shapely.geometry import Polygon, MultiPolygon, mapping
from shapely.ops import unary_union
import wardconfig as wc

_ap = argparse.ArgumentParser(description="Join census KML to BOE districts -> map_data.json")
_ap.add_argument("--ward", default="nakagyo")
_ap.add_argument("--level", default="elem", choices=["elem", "jhs"],
                 help="elem = 小学校区 (default), jhs = 中学校区")
_a = _ap.parse_args(); WARD = _a.ward; LEVEL = _a.level
FIELD = "elem" if LEVEL == "elem" else "jhs"        # which PDF column drives the choropleth
CFG = wc.ward_cfg(WARD); P = wc.paths(WARD)
OUT_PATH = P["map_data"] if LEVEL == "elem" else P["map_data_jhs"]
KMLNS = "{http://www.opengis.net/kml/2.2}"
KML_DIR = str(P["kml_dir"]); KML_GLOB = P["kml_glob"]
ALIAS = CFG.get("aliases", {})
# COLORS / ROMAJI / ORDER come from the city-wide registry, filtered to this ward's schools
# (computed after the PDF data is loaded, below).

# Optional lot-number (番地) split detail for towns the BOE flags "番地により異なる".
# Left empty in this public build: Kyoto City does not publish lot-level rules, and the only
# sources are real-estate aggregators with uncertain reuse terms. With LOTRULES empty, split
# towns simply show the JR/street rule from the PDF (where present) or a "confirm with the
# Board of Education" note. To enrich locally, map town -> {'conf', 'rule':[[range, school],...]}.
LOTRULES = {}

def gf(pm,n):
    for sd in pm.iter(f"{KMLNS}SimpleData"):
        if sd.get("name")==n: return (sd.text or "").strip()
    return ""
def ring(b):
    c=b.find(f"{KMLNS}LinearRing").find(f"{KMLNS}coordinates")
    pts=[]
    for tok in c.text.split():
        p=tok.split(",")
        if len(p)>=2: pts.append((float(p[0]),float(p[1])))
    return pts
def pm_polys(pm):
    out=[]
    for pe in pm.iter(f"{KMLNS}Polygon"):
        oe=pe.find(f"{KMLNS}outerBoundaryIs")
        if oe is None: continue
        try:
            p=Polygon(ring(oe),[ring(ib) for ib in pe.findall(f"{KMLNS}innerBoundaryIs")])
            if not p.is_valid: p=p.buffer(0)
            if not p.is_empty: out.append(p)
        except Exception as e: print("bad",e)
    return out

# PDF data
clean=json.load(open(P["clean"],encoding="utf-8"))
# pdf_schools/split logic key on the chosen level's column (FIELD); pdf_inst keeps BOTH the
# 小学校 and 中学校 value per row so popups can show both regardless of the active level.
pdf_schools=defaultdict(set); pdf_inst=defaultdict(list); pdf_reading={}
for r in clean:
    if r[FIELD]: pdf_schools[r['town']].add(r[FIELD])
    pdf_inst[r['town']].append({'cross':r['cross'],'elem':r['elem'],'jhs':r['jhs'],
        'cond':'・'.join(r['conds']) if r['conds'] else '','varies':r['varies']})
    pdf_reading.setdefault(r['town'],r['read'])
    for e in r['extra']:
        if e[FIELD]: pdf_schools[r['town']].add(e[FIELD])
        pdf_inst[r['town']].append({'cross':r['cross'],'elem':e['elem'],'jhs':e['jhs'],
            'cond':'・'.join(e['conds']) if e['conds'] else '','varies':e['varies']})

# every school named in the PDF (for the geocode lookup used by the nearest-school tiebreaker)
pdf_elem=set()
for r in clean:
    pdf_elem.add(r['elem']); pdf_elem.update(e['elem'] for e in r['extra'])

# school coords (from Nominatim cache)
nomi=json.load(open(P["cache_geo"],encoding="utf-8"))
SCH={s: (nomi["SCHOOL::"+s]["lat"], nomi["SCHOOL::"+s]["lon"]) for s in pdf_elem if "SCHOOL::"+s in nomi}

# parse KML town polygons
raw=[]
for path in sorted(glob.glob(f"{KML_DIR}/{KML_GLOB}")):
    root=ET.parse(path).getroot()
    fn=root.find(f".//{KMLNS}Folder/{KMLNS}name").text.strip()
    moto=re.sub(r"^\d+_\d+","",fn)
    for pm in root.iter(f"{KMLNS}Placemark"):
        s=gf(pm,"S_NAME")
        if not s: continue
        polys=pm_polys(pm)
        if not polys: continue
        town_raw=s[len(moto):] if s.startswith(moto) else s
        town=ALIAS.get(town_raw,town_raw)
        raw.append([moto,town,int(float(gf(pm,"JINKO") or 0)),int(float(gf(pm,"SETAI") or 0)),
                    unary_union(polys)])

# census-town -> PDF-town lookup. Handles the 旧京北町 area, where the census uses bare
# 字-names (e.g. 弓槻) but the BOE list uses 京北-prefixed names (京北弓槻町, or 京北<大字>町).
def pdf_lookup(town, moto):
    if town in pdf_schools: return pdf_schools[town], town
    for alt in (f"京北{town}町", f"京北{moto}町"):
        if alt in pdf_schools: return pdf_schools[alt], alt
    return set(), town

# moto -> current ES (from unambiguous towns)
moto_es=defaultdict(lambda: defaultdict(int))
for moto,town,_,_,_ in raw:
    ss,_=pdf_lookup(town,moto)
    if ss and len(ss)==1: moto_es[moto][next(iter(ss))]+=1

def nearest(cands, lat, lon):
    located=[s for s in cands if s in SCH]
    if not located: return sorted(cands)[0]
    return min(located, key=lambda s:(SCH[s][0]-lat)**2+(SCH[s][1]-lon)**2)

recs=[]; conf_count=Counter(); resolved_amb=[]
for moto,town,pop,hh,geom in raw:
    rp=geom.representative_point(); clat,clon=rp.y,rp.x
    ss,pdfkey=pdf_lookup(town,moto); motoset=set(moto_es[moto].keys())
    if len(ss)==1:
        es=next(iter(ss)); conf='high'
    elif ss:
        cand=ss & motoset
        if not cand: cand=ss
        if len(cand)==1: es=next(iter(cand)); conf='high'
        else:
            es=nearest(cand,clat,clon); conf='med'
            resolved_amb.append((moto,town,sorted(ss),sorted(cand),es))
    else:
        es=(max(moto_es[moto].items(),key=lambda x:x[1])[0] if moto_es[moto] else '?'); conf='low'
    conf_count[conf]+=1
    recs.append({'moto':moto,'town':town,'es':es,'pop':pop,'hh':hh,'conf':conf,'pdfkey':pdfkey,
                 'clat':round(clat,6),'clon':round(clon,6),'geom':geom})

print("polygons:",len(recs),"conf:",dict(conf_count))
print("ambiguous resolutions (",len(resolved_amb),"):")
for a in resolved_amb: print("   ",a[0],a[1],"PDF",a[3],"->",a[4])
print("\npolys per current ES:",dict(Counter(r['es'] for r in recs)))

def rnd(o,nd=5):
    if isinstance(o,(list,tuple)):
        if o and isinstance(o[0],(int,float)): return [round(o[0],nd),round(o[1],nd)]
        return [rnd(x,nd) for x in o]
    return o

# ---- internally-split towns (one physical town divided between schools) ----
split_info={}
for town,xs in pdf_inst.items():
    varies=any(x['varies'] for x in xs)
    cond_dists={x[FIELD] for x in xs if x['cond']}
    if not (varies or len(cond_dists)>=2): continue
    schools=list(dict.fromkeys(x[FIELD] for x in xs if x[FIELD]))
    if len(schools)<2: continue            # same district both sides -> not a split at this level
    parts=[]; seen=set()
    for x in xs:
        if x['cond'] and x[FIELD] and (x['cond'],x[FIELD]) not in seen:
            seen.add((x['cond'],x[FIELD])); parts.append({'cond':x['cond'],'elem':x[FIELD]})
    split_info[town]={'kind':('lot' if varies else 'geo'),'schools':schools,'parts':parts,
                      'lotrule':(LOTRULES.get(town) if LEVEL=='elem' else None)}

# count polygons per split town; where a split town has >1 census polygon, those are the
# real halves (one per former district = one per current school) -> colour each half solid
poly_count=Counter(r['town'] for r in recs)
for r in recs:
    sp=split_info.get(r['town'])
    if sp and poly_count[r['town']]>1 and r['moto'] in sp['schools']:
        r['es']=r['moto']          # former district == the school for this half

# town choropleth FeatureCollections: every split town is hatched (two-colour stripes)
town_feats=[]; split_feats=[]
for r in recs:
    sp=split_info.get(r['town'])
    props={"town":r['town'],"moto":r['moto'],"es":r['es'],"pop":r['pop'],"hh":r['hh'],
        "conf":r['conf'],"reading":pdf_reading.get(r['pdfkey'],''),
        "instances":pdf_inst.get(r['pdfkey'],[]),"clat":r['clat'],"clon":r['clon']}
    feat={"type":"Feature","properties":props,"geometry":rnd(mapping(r['geom']))}
    if sp:
        props['split']=sp; split_feats.append(feat)
    else:
        town_feats.append(feat)
print("hatched split polygons:",len(split_feats),"solid:",len(town_feats))

# ORDER / COLORS / ROMAJI: only schools actually on the map (>=1 polygon, or part of a split).
# This drops PDF-only artifacts (e.g. a malformed row, or an out-of-city school) from the legend.
present=set(r['es'] for r in recs) | {s for sp in split_info.values() for s in sp['schools']}
# drop non-schools from the legend: '?' = census town with no confident PDF match (rendered
# faint gray), and parenthesised out-of-city schools (e.g. 高槻(市) cross-boundary).
present={s for s in present if s!='?' and s not in ('小学校区','中学校区')
         and not re.search(r"[()（）]", s) and len(s)<=6}
ORDER, COLORS, ROMAJI, unregistered = wc.school_order_colors(present, LEVEL)
if unregistered:
    print(f"  ! unregistered {LEVEL} districts:", "、".join(unregistered))

# dissolve by current ES
dist_feats=[]
allb=[180,90,-180,-90]
for s in ORDER:
    polys=[r['geom'] for r in recs if r['es']==s]
    if not polys: continue
    dis=unary_union(polys)
    if dis.geom_type=="Polygon": dis=MultiPolygon([dis])
    rp=dis.representative_point()
    pop=sum(r['pop'] for r in recs if r['es']==s); hh=sum(r['hh'] for r in recs if r['es']==s)
    nt=sum(1 for r in recs if r['es']==s)
    mnx,mny,mxx,mxy=dis.bounds
    allb=[min(allb[0],mnx),min(allb[1],mny),max(allb[2],mxx),max(allb[3],mxy)]
    dist_feats.append({"type":"Feature","properties":{
        "es":s,"romaji":ROMAJI[s],"color":COLORS[s],"pop":pop,"hh":hh,"ntowns":nt,
        "clat":round(rp.y,6),"clon":round(rp.x,6)},"geometry":rnd(mapping(dis))})

schools=[{"name":s,"romaji":ROMAJI[s],"color":COLORS[s],
          "lat":SCH.get(s,(None,None))[0],"lon":SCH.get(s,(None,None))[1]} for s in ORDER]
# split-town summary for the sidebar (all split towns: hatched + true halves), deduped
split_list=[]
coord_of={r['town']:(r['clat'],r['clon']) for r in recs}
for town,sp in split_info.items():
    if town not in coord_of: continue
    c=coord_of[town]
    split_list.append({"town":town,"reading":pdf_reading.get(town,''),"kind":sp['kind'],
                       "schools":sp['schools'],"parts":sp['parts'],"lotrule":sp.get('lotrule'),
                       "clat":c[0],"clon":c[1]})
split_list.sort(key=lambda t:t['town'])
data={"colors":COLORS,"romaji":ROMAJI,"order":ORDER,
      "ward_ja":CFG["name_ja"],"ward_en":CFG["name_en"],
      "schools":schools,
      "townFC":{"type":"FeatureCollection","features":town_feats},
      "splitFC":{"type":"FeatureCollection","features":split_feats},
      "districtFC":{"type":"FeatureCollection","features":dist_feats},
      "splitTowns":split_list,
      "bounds":[round(b,6) for b in allb],
      "n_town_polys":len(town_feats)+len(split_feats),"n_split":len(split_feats),
      "n_districts":len(dist_feats),
      "counts":{s:sum(1 for r in recs if r['es']==s) for s in ORDER},
      "pop":{s:sum(r['pop'] for r in recs if r['es']==s) for s in ORDER}}
data["level"]=LEVEL
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
json.dump(data,open(OUT_PATH,"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
import os
print(f"[{WARD}/{LEVEL}] wrote", OUT_PATH, round(os.path.getsize(OUT_PATH)/1024,1),"KB")
print("bounds:",data["bounds"])
