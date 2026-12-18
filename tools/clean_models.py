# Cleans vehicle model names so the model holds only the model and package (PPV, Police Responder, Pursuit).
# Cab, drive, body and fuel words are removed because nhtsa.json or the Cab Type field already hold them. Cc, Rc and Ec set Cab Type (field cab).
# Police units that NHTSA decodes as police but whose model lacks the package get the package name. Safe to run again. Run after apply_nhtsa_cleanup.py.
import json, re, collections, sys
V = json.load(open('vehicles.json')); N = json.load(open('nhtsa.json')); T = json.load(open('tags.json'))['assets']
DRV = {'4X2', '4X4', '2WD', '4WD', 'AWD', 'RWD', 'FWD'}
CABT = {'CC': 'Crew', 'RC': 'Regular', 'EC': 'Extended'}
NCAB = {'Crew/Super Crew/Crew Max': 'Crew', 'Extra/Super/Quad/Double/King/Extended': 'Extended', 'Regular': 'Regular'}
POL = re.compile(r'police|ppv|pursuit|interceptor|responder|ssv|special service', re.I)
PKG = {('Chevrolet', 'TAHOE'): 'Tahoe PPV', ('Dodge', 'CHARGER'): 'Charger Pursuit', ('Dodge', 'DURANGO'): 'Durango Pursuit',
       ('Ford', 'EXPLORER'): 'Police Interceptor Utility', ('Ford', 'F150'): 'F150 Police Responder'}
log = []; nm = nc = 0
for v in V:
    a = v['asset']; m = (v.get('model') or '').strip(); n = N.get(a)
    if not m or 'Trailer' in T.get(a, []): continue
    keep = []; cab = ''; drv = ''
    for t in m.split():
        u = t.upper().strip('.,')
        if u in CABT: cab = CABT[u]; continue
        if u in DRV:
            if not (n and n.get('dv')): drv = {'4X4': '4WD', '4WD': '4WD', '4X2': '2WD', '2WD': '2WD', 'AWD': 'AWD', 'RWD': '2WD', 'FWD': '2WD'}[u]
            continue
        if n and u == 'PICKUP' and n.get('bc') == 'Pickup': continue
        if n and u == 'HYBRID' and n.get('el') == 'Hybrid': continue
        if n and u == 'GAS' and n.get('fu') == 'Gasoline': continue
        if n and u == 'DIESEL' and n.get('fu') == 'Diesel': continue
        keep.append(t)
    new = ' '.join(keep)
    new = re.sub(r'\bTahoe Police\b', 'Tahoe PPV', new)
    new = re.sub(r'^F-(\d{3})\b', r'F\1', new)
    new = re.sub(r'^Rav4\b', 'RAV4', new, flags=re.I) if re.match(r'rav4\b', new, re.I) else new
    if v.get('make') == 'Ford' and re.match(r'Explorer\s+(Police|Interceptor|PIU)', new, re.I): new = 'Police Interceptor Utility'
    # police package from NHTSA trim when the model lacks it
    if n and POL.search(n.get('t') or '') and not POL.search(new):
        k = (v.get('make'), re.sub(r'[^A-Z0-9]', '', new.split()[0].upper()) if new else '')
        if k in PKG: new = PKG[k]
    nv = {}
    if new and new != m: nv['model'] = new
    if cab and v.get('cab') != cab: nv['cab'] = cab
    if drv and v.get('drive') != drv: nv['drive'] = drv
    if nv:
        nc_ = NCAB.get(n.get('cab')) if n else ''
        note = ('Fleet record says %s, NHTSA says %s' % (cab, nc_)) if cab and nc_ and cab != nc_ else ''
        log.append([a, v.get('year'), v.get('make'), m, nv.get('model', m), cab, note])
        v.update(nv)
print(len(log), 'units changed')
if '--dry' not in sys.argv:
    json.dump(V, open('vehicles.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(log, open('/tmp/model_log.json', 'w'))
