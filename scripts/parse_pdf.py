# -*- coding: utf-8 -*-
"""Parse a Kyoto City Board of Education "通学区域 町名一覧" PDF into structured JSON.

One record per town row: town name, kana reading, cross-street note, elementary-school
district, junior-high district, plus split flags (varies-by-lot / JR-line / street).
Sub-rows that split a town across schools (e.g. "JR山陰線以北/以南") are merged into the
parent record's `extra` list.

Usage:  python scripts/parse_pdf.py --ward nakagyo
"""
import sys, re, json
from pathlib import Path
import fitz  # PyMuPDF

# 行政区 (ward) prefixes to strip from the start of the 町名 cell
WARDS = ('北','上京','左京','中京','東山','下京','南','右京','伏見','山科','西京')
COND_PAT = re.compile(r'(ＪＲ山陰線以[北南西東]|西大路通以[東西])')
VARIES_PAT = '番地等によって'

def colname(x):
    if x < 50:  return 'no'    # No. column ~x40-45; 町名 starts ~x55-70 (varies by ward)
    if x < 200: return 'town'
    if x < 348: return 'read'
    if x < 485: return 'mid'   # 備考(note) + 小学校区(elem); 中学校区 starts ~x495 in some wards
    if x < 545: return 'jhs'
    return 'idx'

def parse(pdf_path):
    doc = fitz.open(pdf_path)
    raw = []
    for pno in range(doc.page_count):
        page = doc[pno]
        spans = []
        for b in page.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                for s in ln["spans"]:
                    x0 = s["bbox"][0]; y0 = s["bbox"][1]; yc = (s["bbox"][1]+s["bbox"][3])/2
                    sz = round(s["size"], 1); t = s["text"].strip()
                    if not t or yc <= 55 or yc >= 790 or x0 >= 545: continue
                    if sz <= 5.5: continue          # drop tiny "same-name in other ward" notes
                    spans.append((x0, y0, yc, sz, t))
        # anchor rows on the 小学校区 column tokens (size ~9.1, x 445-485)
        anchors = sorted(yc for (x0, y0, yc, sz, t) in spans if 445 <= x0 < 485 and 6.9 < sz < 10.6)
        if not anchors: continue
        rows = {a: [] for a in anchors}
        for sp in spans:
            rows[min(anchors, key=lambda e: abs(e-sp[2]))].append(sp)
        for a in anchors:
            items = sorted(rows[a], key=lambda sp: (round(sp[1]/3), sp[0]))  # top-to-bottom, left-to-right
            rec = {'no':'','town':'','read':'','cross':'','elem':'','jhs':'','varies':False,'conds':[],'_p':pno+1}
            for (x0, y0, yc, sz, t) in items:
                c = colname(x0)
                if c == 'no':   rec['no']   += t
                elif c == 'town': rec['town'] += t
                elif c == 'read':
                    if t.startswith('【'): rec['cross'] += t.strip('【】')
                    else: rec['read'] += t
                elif c == 'mid':
                    if 445 <= x0 < 485 and 6.9 < sz < 10.6:
                        rec['elem'] += t
                    else:
                        if VARIES_PAT in t: rec['varies'] = True
                        rec['conds'] += COND_PAT.findall(t)
                        cr = re.findall(r'【(.+?)】', t)
                        if cr: rec['cross'] += ''.join(cr)
                elif c == 'jhs': rec['jhs'] += t
            cm = COND_PAT.findall(rec['read'])
            if cm:
                rec['conds'] += cm
                rec['read'] = COND_PAT.sub('', rec['read'])
            if VARIES_PAT in rec['read']:
                rec['varies'] = True
                rec['read'] = re.split(VARIES_PAT, rec['read'])[0]
            tw = rec['town']
            for w in WARDS:
                if tw.startswith(w): tw = tw[len(w):]; break
            rec['town'] = tw
            raw.append(rec)

    # A long school/JHS name whose cell wraps can be captured twice by the row anchor,
    # yielding an exact double (e.g. "衣笠衣笠"). Collapse exact doubles.
    def dedouble(s):
        s = s.replace("（", "(").replace("）", ")")   # normalise so half/full-width doubles collapse
        n = len(s)
        while n >= 2 and n % 2 == 0 and s[:n//2] == s[n//2:]:
            s = s[:n//2]; n = len(s)
        return s
    for r in raw:
        r['elem'] = dedouble(r['elem']); r['jhs'] = dedouble(r['jhs'])
        # 小中一貫校 (combined elementary+middle, name ends 小中) list the school only in the
        # 小学校区 column; it *is* the junior high too, so mirror it into an empty 中学校区.
        if not r['jhs'] and r['elem'].endswith('小中'): r['jhs'] = r['elem']

    # merge continuation sub-rows (empty town) into the previous record's `extra`
    merged = []
    for r in raw:
        if r['town'] == '' and merged:
            merged[-1]['extra'].append({'elem': r['elem'], 'jhs': r['jhs'],
                                        'conds': r['conds'], 'varies': r['varies']})
        else:
            r['extra'] = []
            merged.append(r)
    return merged

def main():
    import argparse, wardconfig as wc
    ap = argparse.ArgumentParser(description="Parse a Kyoto BOE 通学区域 PDF into clean.json")
    ap.add_argument("--ward", default="nakagyo", help="ward slug (see data/wards.json)")
    args = ap.parse_args()
    p = wc.paths(args.ward)
    p["clean"].parent.mkdir(parents=True, exist_ok=True)
    out = parse(str(p["pdf"]))
    p["clean"].write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    empty = sum(1 for r in out if not r['town'] or not r['elem'])
    print(f"[{args.ward}] parsed {len(out)} town records ({empty} incomplete) -> {p['clean']}")

if __name__ == "__main__":
    main()
