# Cleans vehicle model names so the model holds only the model and package (PPV, Police Responder, Pursuit).
# Cab, drive, body and fuel words are removed because nhtsa.json or the Cab Type field already hold them. Cc, Rc and Ec set Cab Type (field cab).
# Police units that NHTSA decodes as police but whose model lacks the package get the package name. Safe to run again. Run after apply_nhtsa_cleanup.py.
import json, re, collections, sys
V = json.load(open('data/vehicles.json')); N = json.load(open('data/nhtsa.json')); T = json.load(open('data/tags.json'))['assets']
DRV = {'4X2', '4X4', '2WD', '4WD', 'AWD', 'RWD', 'FWD'}
CABT = {'CC': 'Crew', 'RC': 'Regular', 'EC': 'Extended'}
NCAB = {'Crew/Super Crew/Crew Max': 'Crew', 'Extra/Super/Quad/Double/King/Extended': 'Extended', 'Regular': 'Regular'}
POL = re.compile(r'police|ppv|pursuit|interceptor|responder|ssv|special service', re.I)
PKG = {('Chevrolet', 'TAHOE'): 'Tahoe PPV', ('Dodge', 'CHARGER'): 'Charger PPV', ('Dodge', 'DURANGO'): 'Durango PPV',
       ('Ford', 'EXPLORER'): 'Explorer PPV', ('Ford', 'F150'): 'F150 PPV'}
CHASSIS = set(['Ford', 'International', 'Isuzu', 'Peterbilt', 'Chevrolet', 'GMC', 'Ram', 'Freightliner', 'Hino', 'Mack'])
BODY = [  # (pattern, body text or function, body type tag)
 (r'\bwachs valve\b', 'Wachs Valve Turner', None),
 (r'\b(enclosed|encl|encolosed)\s+(utility|service|srv)\s+body\b', 'Enclosed Utility Body', 'Utility Truck'),
 (r'\b(enclosed\s+)?kuv(\s+(utility|service))?(\s+body)?\b', 'KUV Utility Body', 'Utility Truck'),
 (r'\butility\s+(body\s+)?(with|w)\s+crane\b', 'Utility Body with Crane', 'Utility Truck'),
 (r'\b(utility|service|srv)\s+body\b|\butility\b', 'Utility Body', 'Utility Truck'),
 (r'\bstake\s+body\b', 'Stake Body', 'Flatbed Truck'),
 (r'\bflatbed\b', 'Flatbed', 'Flatbed Truck'),
 (r'\bbox truck\b', 'Box', 'Box Truck'),
 (r'\butilimaster\s+stepvan\b', 'Utilimaster Stepvan', 'Van'),
 (r'\bcube van(\s+cctv)?\b', lambda m: 'Cube Van, CCTV' if m.group(1) else 'Cube Van', 'Van'),
 (r'\b(high|med)\s+roof\s+passenger\s+van\b', lambda m: 'Passenger Van, %s Roof' % m.group(1).title(), 'Van'),
 (r'\bpassenger\s+van\b', 'Passenger Van', 'Van'),
 (r'\bcargo\s+van\b', 'Cargo Van', 'Van'),
 (r"\btandem\s+axle\s+dump\b", 'Tandem Axle Dump', 'Dump Truck'),
 (r"\btandem\s+dump\b", 'Tandem Dump', 'Dump Truck'),
 (r"\bdump\s+(\d+)\s*cy\b", lambda m: 'Dump %s CY' % m.group(1), 'Dump Truck'),
 (r"\b(\d+)'\s+dump\b", lambda m: '%s ft Dump' % m.group(1), 'Dump Truck'),
 (r'\bdump\b', 'Dump', 'Dump Truck'),
]
BTAGS = set(['Pickup', 'Utility Truck', 'Flatbed Truck', 'Box Truck', 'Van', 'Dump Truck', 'Vac Truck', 'Heavy Truck', 'Crane Truck', 'Specialty Vehicle'])
retag = []
log = []; nm = nc = 0
DRVMAP = {'4X4': '4WD', '4WD': '4WD', '4X2': '4x2', '2WD': '4x2', 'AWD': 'AWD', 'RWD': 'RWD', 'FWD': 'FWD'}
old = {}
for a in sys.argv:
    if a.startswith('--old='): old = dict((x['asset'], x) for x in json.load(open(a[6:])))  # one time: model words from an earlier vehicles.json
BODYTAG = {}
for v in V:
    a = v['asset']; m = (v.get('model') or '').strip(); n = N.get(a); tg = T.get(a, [])
    if not m or 'Trailer' in tg: continue
    src = (old.get(a, {}).get('model') or m)
    keep = []; cab = ''; drv = ''; wh = ''; fuel = ''
    for t in src.split():
        u = t.upper().strip('.,')
        if u in CABT: cab = CABT[u]; continue
        if u in DRV: drv = DRVMAP[u]; continue
        if u in ('DRW', 'SRW'): wh = 'Dual Rear Wheel' if u == 'DRW' else 'Single Rear Wheel'; continue
        if u in ('HYBRID', 'PLUG-IN'):
            if not (n and (n.get('el') in ('Hybrid', 'PHybrid') or 'Electric' in (n.get('fu') or ''))): fuel = 'Gasoline / Electric'
            continue
        if n and u == 'PICKUP' and n.get('bc') == 'Pickup': continue
        if n and u == 'GAS' and n.get('fu') == 'Gasoline': continue
        if n and u == 'DIESEL' and n.get('fu') == 'Diesel': continue
        keep.append(t)
    new = ' '.join(keep)
    new = re.sub(r'\bTahoe Police\b', 'Tahoe PPV', new)
    new = re.sub(r'^F-(\d{3})\b', r'F\1', new)
    new = re.sub(r'^Rav4\b', 'RAV4', new, flags=re.I) if re.match(r'rav4\b', new, re.I) else new
    new = re.sub(r'^(Charger|Durango) Pursuit\b', r'\1 PPV', new)
    new = re.sub(r'^F150 Police Responder\b', 'F150 PPV', new)
    if v.get('make') == 'Ford' and re.match(r'(Explorer\s+(Police|Interceptor|PIU)|Police Interceptor Utility)', new, re.I): new = 'Explorer PPV'
    if v.get('make') == 'John Deere':  # Deere writes the line first (Gator TX, Gator HPX615E, Pro Gator 2020A)
        new = re.sub(r'^(\S+) Gator$', r'Gator \1', new); new = re.sub(r'^(\S+) Pro Gator$', r'Pro Gator \1', new)
    if 'K9' in tg or 'K-9' in tg: new = re.sub(r'\s+K-9$', '', new)
    # police package from NHTSA trim when the model lacks it
    if n and POL.search(n.get('t') or '') and not re.search(r'ppv|ssv', new, re.I):
        k = (v.get('make'), re.sub(r'[^A-Z0-9]', '', new.split()[0].upper()) if new else '')
        if k in PKG: new = PKG[k]
    # body words (chassis makes only, never police units)
    body = ''; btag = None
    if v.get('make') in CHASSIS and not re.search(r'ppv|ssv', new, re.I):
        for pat, txt, bt in BODY:
            mm = re.search(pat, new, re.I)
            if mm:
                body = txt(mm) if callable(txt) else txt; btag = bt
                new = (new[:mm.start()] + ' ' + new[mm.end():]).strip()
                if body in ('Wachs Valve Turner',): break
                break
        if 'Ambulance' in tg: new = re.sub(r'\s*\bAmbulance\b', '', new, flags=re.I)
        if v.get('make') == 'International': new = re.sub(r'^([A-Za-z]{1,3})(\d+)\b', lambda x: x.group(1).upper() + x.group(2), new)
        if v.get('make') == 'Isuzu': new = re.sub(r'^Npr\b', 'NPR', new); new = re.sub(r'\bHd\b', 'HD', new)
        new = re.sub(r'\s+', ' ', new).strip()
    if body and body in ('Ambulance',): body = ''
    nv = {}
    if new and new != m: nv['model'] = new
    if cab and v.get('cab') != cab: nv['cab'] = cab
    if drv and v.get('drive') != drv and (drv == 'AWD' or not (n and n.get('dv')) or v.get('drive')): nv['drive'] = drv
    if wh and v.get('wheelConfig') != wh: nv['wheelConfig'] = wh
    if fuel and v.get('fuel') != fuel: nv['fuel'] = fuel
    if body and v.get('body') != body: nv['body'] = body
    # Collective Data's Wheel Config held drive words (4X2, 4X4, AWD). Drive has its own field now.
    wc = (v.get('wheelConfig') or '').upper()
    if wc in ('4X2', '4X4', 'AWD', '4X4 DRW', 'DRW') and 'wheelConfig' not in nv:
        dw = wc.replace(' DRW', '')
        if dw in DRVMAP and not (n and n.get('dv')) and not nv.get('drive') and not v.get('drive'): nv['drive'] = DRVMAP[dw]
        if dw == 'AWD' and (n or {}).get('dv') != 'AWD': nv['drive'] = 'AWD'
        nv['wheelConfig'] = 'Dual Rear Wheel' if 'DRW' in wc else ''
    if btag:  # Body Type tag follows the body
        cur = [t for t in tg if t in BTAGS]
        if btag not in tg and not any(t in ('Ambulance', 'Fire Apparatus', 'Bus') for t in tg):
            retag.append((a, cur, btag))
    if nv:
        nc_ = NCAB.get(n.get('cab')) if n else ''
        note = ('Fleet record says %s, NHTSA says %s' % (cab, nc_)) if cab and nc_ and cab != nc_ else ''
        log.append([a, v.get('year'), v.get('make'), src, nv.get('model', m), cab, note, nv.get('body', ''), nv.get('wheelConfig', ''), nv.get('drive', ''), nv.get('fuel', '')])
        v.update(nv)
        if v.get('wheelConfig') == '': v['wheelConfig'] = ''
print(len(log), 'units changed;', len(retag), 'body type tags to change')
for r in retag: print('  tag', r)
if '--dry' not in sys.argv:
    json.dump(V, open('data/vehicles.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    if retag:
        TT = json.load(open('data/tags.json'))
        for a, cur, bt in retag:
            TT['assets'][a] = [t for t in TT['assets'].get(a, []) if t not in BTAGS] + [bt]
        json.dump(TT, open('data/tags.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(log, open('/tmp/model_log.json', 'w'))
