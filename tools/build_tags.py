# Assigns kind and attribute tags to every vehicle from its class code, category and type, and builds tagtpl.json
# (the autofill template for each tag). Existing tags in tags.json are kept. FEMA codes are never used as tags.
import json, re, collections
V = json.load(open('data/vehicles.json')); T = json.load(open('data/tags.json'))
g = lambda x, k: str(x.get(k) or '')
def parts(cc):
    cc = re.sub(r'\s*\(nrc\)|\s*\(rrc\)', '', cc, flags=re.I).strip()
    code = cc.split(' - ')[0].strip(); name = cc[len(code):].lstrip(' -').lower()
    m = re.match(r'(\d+)([A-Z0-9]*)', code)
    return (int(m.group(1)) if m else None), (m.group(2) if m else ''), name, code
def kinds(x):
    cc = g(x, 'classCode'); n, s, name, code = parts(cc); cat = g(x, 'category'); typ = g(x, 'type').lower(); out = []
    L = s[:1]
    if n is None:
        if cat == 'Fleet Tools & Equipment' or cc.startswith('Compressor'): return ['Shop Equipment']
    elif n in (0,): out = ['Sedan']
    elif n in (2, 3, 14, 8, 11, 15, 12, 20, 21, 22, 23, 5, 33, 6, 74, 76, 78, 17, 18):
        pass
    if n is not None:
        if n == 2: out = ['Sedan'] if L == 'A' else ['Pickup'] if L == 'C' else ['SUV']
        elif n == 3: out = ['Sedan'] if L == 'A' else ['SUV']
        elif n == 14: out = ['K9'] + (['Sedan'] if L == 'A' else ['SUV'] if L == 'B' else ['Pickup'])
        elif n in (5, 8, 11, 33): out = ['SUV']
        elif n == 12:
            out = ['Sedan'] if L in 'AD' else ['SUV'] if L == 'B' else ['Van'] if L in 'CG' else ['Pickup']
        elif n == 15: out = ['Specialty Vehicle']
        elif n == 17: out = ['Van'] if L in 'BC' else ['SUV']
        elif n == 18: out = ['Specialty Vehicle']
        elif n in (6, 20, 74): out = ['Pickup']
        elif n == 21: out = ['Pickup']
        elif n == 22: out = ['Utility Truck'] if L == 'B' else ['Pickup']
        elif n == 23: out = {'A': ['Pickup'], 'B': ['Utility Truck'], 'C': ['Flatbed Truck'], 'D': ['Dump Truck'], 'E': ['Box Truck']}.get(L, ['Pickup'])
        elif n in (24, 25, 26) and 'box van' in typ: out = ['Box Truck']
        elif n == 24: out = {'A': ['Utility Truck'], 'B': ['Flatbed Truck'], 'C': ['Dump Truck'], 'D': ['Aerial Truck'], 'E': ['Vac Truck'], 'F': ['Box Truck']}.get(L, ['Heavy Truck'])
        elif n == 25: out = {'A': ['Utility Truck'], 'B': ['Flatbed Truck'], 'C': ['Dump Truck'], 'D': ['Aerial Truck'], 'F': ['Crane Truck'], 'J': ['Fuel Truck']}.get(L, ['Heavy Truck'])
        elif n == 26: out = {'A': ['Utility Truck'], 'C': ['Dump Truck'], 'D': ['Crane Truck']}.get(L, ['Heavy Truck'])
        elif n in (28,): out = ['Bus']
        elif n in (30, 31, 32): out = ['Van']
        elif n == 38: out = ['Vac Truck']
        elif n == 40: out = ['Heavy Truck']
        elif n == 41: out = ['Sweeper']
        elif n in (51, 52): out = ['Aerial Truck']
        elif n in (43, 44, 46, 48, 53, 55, 56, 58): out = ['Heavy Equipment']
        elif n in (54, 64): out = ['Tractor']
        elif n == 57: out = ['Lift or Forklift']
        elif n in (59, 60, 61, 63): out = ['Mower']
        elif n == 65: out = ['Turf Equipment']
        elif n in (7, 62, 66): out = ['Cart or ATV']
        elif n == 75: out = ['Cart or ATV', 'Ambulance']
        elif n == 67: out = ['Golf Cart']
        elif n == 68: out = ['Tractor', 'Beach'] if L == 'A' else ['Beach']
        elif n in (70, 71, 73): out = ['Fire Apparatus']
        elif n == 72: out = ['Ambulance']
        elif n == 76: out = ['SUV', 'Fire Command']
        elif n == 78: out = ['Pickup', 'Fire Command']
        elif 80 <= n <= 87 or n == 29: out = ['Trailer']
        if n == 76 and 'Fire Command' not in out: out.append('Fire Command')
        if n == 78 and 'Fire Command' not in out: out.append('Fire Command')
    if not out:  # class 92, blank or unlisted codes fall back to category and type
        fb = {'Motorcycles': 'Motorcycle', 'Trailer': 'Trailer', 'Water Craft': 'Boat', 'Golf Carts': 'Golf Cart', 'Beach Equipment': 'Beach',
              'Fleet Tools & Equipment': 'Shop Equipment', 'Welders And Generators': 'Generator', 'Turf - Engine': 'Mower', 'Turf - No Engine': 'Turf Equipment',
              'Vans': 'Van', 'Automobiles': 'Sedan', 'Police SUV': 'SUV', 'Police Car': 'Sedan', 'ATV & Utility Vehicles': 'Cart or ATV',
              'Excavating, Paving & Loading Equipment': 'Heavy Equipment', 'Tractors , Implements, & Lifts': 'Tractor', 'Rescue & Pumper': 'Fire Apparatus',
              'Street Sweeping/Sewer Cleaning': 'Vac Truck', 'Light Duty Truck': 'Pickup', 'Trucks, General Use': 'Heavy Truck', 'Heavy Duty Truck': 'Heavy Truck'}
        if cat in fb: out = [fb[cat]]
        if 'trailer' in typ: out = ['Trailer']
        if 'boat' in typ or 'water craft' in cat.lower(): out = ['Boat']
    return out
def attrs(x):
    cc = g(x, 'classCode'); low = cc.lower(); tok = cc.split(' - ')[0]; out = []
    if 'hybrid' in low: out.append('Hybrid')
    if 'electric' in low or 'ev ' in g(x, 'type').lower(): out.append('Electric')
    if '4x4' in low or re.match(r'\d+[A-Z]*4', tok): out.append('4x4')
    if '(nrc)' in low or re.match(r'\d+[A-Z0-9]*X', tok) or cc.startswith('92 -'): out.append('Department Owned')
    return out
DEPTS = {g(x, 'dept') for x in V if g(x, 'dept')}
old = T['assets']; new = {}; cnt = collections.Counter()
for x in V:
    a = x['asset']; have = list(old.get(a, [])); add = kinds(x) + attrs(x) + ([g(x, 'dept')] if g(x, 'dept') else [])
    for t in add:
        if t not in have: have.append(t)
    if 'Shop Equipment' in have or a == 'V100064':          # Fleet owns shop equipment, so the Public Works tag becomes Fleet
        have = [t for t in have if t not in ('Public Works', 'Tool Room')]
        for t in (['Shop Equipment'] if a == 'V100064' else []) + ['Fleet']:
            if t not in have: have.append(t)
    if g(x, 'dept') == 'Tool Room' or 'Shop Tools' in have:  # hand tools, not equipment
        have = [t for t in have if t not in ('Shop Equipment', 'Tool Room', 'Public Works')]
        for t in ('Shop Tools', 'Fleet'):
            if t not in have: have.append(t)
    if have: new[a] = have
    for t in have: cnt[t] += 1
base = ['Marked', 'Unmarked', 'K9', 'Vac Truck', 'High Water Response', 'Beach']
lst = base + sorted(t for t in cnt if t not in base)
json.dump({'list': lst, 'assets': new}, open('data/tags.json', 'w'), separators=(',', ':'))
print(len(new), 'vehicles tagged,', len(lst), 'tags'); print(cnt.most_common())
print('untagged', [x['asset'] for x in V if x['asset'] not in new][:20])
# templates
FIELDS = ['category', 'type', 'lifeCycle', 'meterType', 'fuelTank', 'oilType', 'wheelConfig', 'replacementModel']
tpl = {}
byTag = collections.defaultdict(list)
for x in V:
    if g(x, 'status').startswith('Retired'): continue
    for t in new.get(x['asset'], []): byTag[t].append(x)
for t, vs in byTag.items():
    if len(vs) < 3 or t in DEPTS or t in ('Department Owned', 'Hybrid', 'Electric', '4x4'): continue
    f = {}
    for k in FIELDS:
        c = collections.Counter(g(x, k) for x in vs if g(x, k) not in ('', '0', 'False'))
        if not c: continue
        val, n = c.most_common(1)[0]
        if n / len(vs) >= 0.6 and n >= 3: f[k] = val
    tpl[t] = {'n': len(vs), 'f': f}
json.dump(tpl, open('data/tagtpl.json', 'w'), separators=(',', ':'))

