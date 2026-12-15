#!/usr/bin/env python3
"""Adds organized fields to inventory.json: pt (part), sp (size or spec), tt (tire type), mk (make), md (model or variant), ps (position).
Run after tools/build_parts_usage.py: python3 tools/clean_inventory.py
Items that are in parts.json (the reviewed catalog) use its values. The rest are parsed from the description and item number."""
import json, re, collections

inv = json.load(open('inventory.json'))
cat = {p['pn']: p for p in json.load(open('parts.json'))}

def alpha(pn):
    m = re.match(r'[A-Za-z]+', pn)
    return m.group(0).upper() if m else ''

# prefix -> make, learned from the reviewed catalog and from items that already carry a maker
votes = collections.defaultdict(collections.Counter)
for pn, p in cat.items():
    if p.get('br') and alpha(pn): votes[alpha(pn)][p['br']] += 1
for x in inv:
    if x.get('m') and alpha(x['i']): votes[alpha(x['i'])][x['m']] += 1
pref = {k: c.most_common(1)[0][0] for k, c in votes.items() if len(k) >= 2}
# tire makers seen in the item numbers but not in the data above. Guesses until confirmed.
for k, v in (('BFG', 'BFGoodrich'), ('BST', 'Bridgestone'), ('MIC', 'Michelin')):
    pref.setdefault(k, v)
brands = sorted({v for v in pref.values()} | {p['br'] for p in cat.values() if p.get('br')}, key=lambda s: -len(s))

SIZE = [
    r'\d{2,3}/\d{2}Z?R-?\d{2}(?:\.\d)?', r'\d{2}(?:\.\d)?R-?\d{2}(?:\.\d)?', r'\d{1,3}(?:\.\d+)?\s?[Xx]\s?\d{1,4}(?:\.\d+)?(?:\s?[Xx]\s?\d{1,3}(?:\.\d+)?)?',
    r'\d+W-?\d+', r'\d+(?:\.\d+)?\s?(?:OZ|QT|GAL|IN|MM|PSI|VOLT|V|AMP|FT|LB|LBS|PLY|PK)\b', r'GROUP\s?[A-Z0-9]+']
SIZE_PRI = [re.compile(r'(?<![A-Za-z0-9])(' + p + r')(?![A-Za-z0-9])', re.I) for p in SIZE]
SIZE_RE = re.compile(r'(?<![A-Za-z0-9])(' + '|'.join(SIZE) + r')(?![A-Za-z0-9])', re.I)
POS = [('LH', 'Left'), ('RH', 'Right'), ('LEFT', 'Left'), ('RIGHT', 'Right'), ('FRONT', 'Front'), ('REAR', 'Rear'), ('UPPER', 'Upper'), ('LOWER', 'Lower'), ('INNER', 'Inner'), ('OUTER', 'Outer'), ('FR', 'Front')]

def title(s):
    out = []
    for w in re.split(r'(\s+)', s):
        if not w.strip(): out.append(w); continue
        if any(ch.isdigit() for ch in w) or w.upper() in ('A/C', 'AC', 'ABS', 'LED', 'PTO', 'HD', 'GM', 'EGR', 'DEF', 'TPMS', 'USB', 'LCD', 'DOT'):
            out.append(w.upper())
        else: out.append(w.capitalize())
    return ''.join(out)

def make_of(x):
    if x.get('m'): return x['m']
    a = alpha(x['i'])
    for n in range(len(a), 1, -1):
        if a[:n] in pref: return pref[a[:n]]
    return ''

n_cat = n_parsed = 0
for x in inv:
    for k in ('pt', 'sp', 'mk', 'md', 'ps'): x.pop(k, None)
    p = cat.get(x['i'])
    if p:
        x['pt'] = p['t']; x['sp'] = p.get('sp', ''); x['mk'] = p.get('br', '') or make_of(x); x['md'] = p.get('v', ''); x['ps'] = p.get('pos', ''); n_cat += 1
        continue
    d = re.sub(r'\s+', ' ', (x.get('d') or '').strip())
    parts = re.split(r'\s*[;,]\s*', d, maxsplit=1)
    head, rest = parts[0], (parts[1] if len(parts) > 1 else '')
    mk = make_of(x)
    sp = ''
    m = None
    for rx in SIZE_PRI:
        m = rx.search(rest) or rx.search(head)
        if m: break
    if m: sp = re.sub(r'\s', '', m.group(1).upper()) if not m.group(1).upper().startswith('GROUP') else m.group(1).upper()
    pos = []
    for tok, name in POS:
        if re.search(r'(?<![A-Za-z])' + tok + r'(?![A-Za-z])', d, re.I) and name not in pos: pos.append(name)
    md = rest
    if sp: md = m.re.sub('', md, count=1)
    for b in brands:
        md = re.sub(r'(?<![A-Za-z])' + re.escape(b) + r'(?![A-Za-z])', '', md, flags=re.I)
    for tok, _ in POS:
        md = re.sub(r'(?<![A-Za-z])' + tok + r'(?![A-Za-z])', '', md, flags=re.I)
    md = re.sub(r'[;,]', ' ', md); md = re.sub(r'\s+', ' ', md).strip(' -/')
    x['pt'] = title(head); x['sp'] = sp; x['mk'] = mk; x['md'] = title(md); x['ps'] = ' '.join(pos)
    n_parsed += 1
# Tire type. P, LT and ST before the width (or C and LT after the rim) say what the tire is built for. Tires with none are metric sizes.
TT = {'P': 'Passenger (P)', 'LT': 'Light Truck (LT)', 'ST': 'Trailer (ST)', 'C': 'Commercial (C)'}
for x in inv:
    x.pop('tt', None)
    s = x.get('sp') or ''
    m = re.match(r'^(P|LT|ST)(\d{2,3}/\d{2}.*)$', s)
    if m:
        x['tt'] = TT[m.group(1)]; x['sp'] = m.group(2); continue
    m = re.match(r'^(\d{2,3}/\d{2}Z?R-?\d{2}(?:\.\d)?)(C|LT)$', s)
    if m:
        x['tt'] = TT[m.group(2)]; x['sp'] = m.group(1); continue
    if re.match(r'^\d{2,3}/\d{2}Z?R-?\d{2}', s): x['tt'] = 'Metric'
# The item master has the same item number twice when a row came through with no description. Keep the one with the description.
seen = {}
for x in inv:
    if x.get('d') or x['i'] not in seen: seen.setdefault(x['i'], x)
inv = [x for x in inv if x.get('d') or seen.get(x['i']) is x or not any(y is not x and y['i'] == x['i'] and y.get('d') for y in inv)]
json.dump(inv, open('inventory.json', 'w'), separators=(',', ':'))
print(len(inv), 'items,', n_cat, 'from the reviewed catalog,', n_parsed, 'parsed')
