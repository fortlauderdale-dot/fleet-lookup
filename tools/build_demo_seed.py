# Builds demo_seed.json, sample part requests and status history for the Parts Review page.
# Every record carries demo:1 so the Clear sample data button can remove it. Times are best guesses.
# Usage: python3 tools/build_demo_seed.py
import json, random, datetime as dt
from zoneinfo import ZoneInfo

R = random.Random(1214)
NY = ZoneInfo('America/New_York')
NOWMS = int(dt.datetime(2026, 12, 14, 10, 45, tzinfo=NY).timestamp() * 1000)
HR = 3600 * 1000
TECHS = ['Russell Hunt', 'Obrian Fleurinord', 'Dhanraj Rampersad', 'Trenon James', 'Anel Bien-Aime', 'Derrick Reid', 'Alex Mastrapa', 'David Orozco']
WO = json.load(open('workorders.json'))
CAT = json.load(open('parts.json'))
SMALL = [c for c in CAT if 5 <= c['cost'] <= 900]
BIG = [c for c in CAT if c['cost'] > 1000]

def ms(iso):
    return int(dt.datetime.strptime(iso, '%Y-%m-%dT%H:%M').replace(tzinfo=NY).timestamp() * 1000)

def day(t):
    return dt.datetime.fromtimestamp(t / 1000, NY).strftime('%Y-%m-%d')

def U(a, b):
    return R.uniform(a, b)

out = {'preq': {}, 'wolog': {}, 'wonotes': {}}
num = [0]

def steps(o, e, fr):
    """Cumulative times from open o to end e using fractions of the window, at least 20 minutes apart."""
    t, res = o, []
    for a, b in fr:
        t = max(t + 20 * 60000, t + (e - o) * U(a, b))
        res.append(int(t))
    return res

def items(big=False):
    if big:
        c = R.choice(BIG)
        return [{'pn': c['pn'], 'name': c['d'] or c['name'], 'qty': 1, 'cost': c['cost']}]
    return [{'pn': c['pn'], 'name': c['d'] or c['name'], 'qty': R.choice([1, 1, 1, 2, 4]), 'cost': c['cost']} for c in R.sample(SMALL, R.choice([1, 1, 2, 3]))]

def build(w, kind, big=None):
    tech = w.get('t') or TECHS[w['n'] % len(TECHS)]
    o = ms(w['d'])
    closed = kind == 'done'
    e = ms(w['c']) if closed else NOWMS
    fr = [(0.01, 0.05), (0.04, 0.12), (0.03, 0.10), (0.15, 0.35), (0.02, 0.06)]
    shop, reqt, ordt, avt, pickt = steps(o, e, fr)
    def log(i, frm, to, by, at):
        out['wolog']['demo-%d-%d' % (w['n'], i)] = {'wo': w['n'], 'from': frm, 'fromSs': '', 'to': to, 'toSs': '', 'by': by, 'at': at, 'note': '', 'demo': 1}
    log(1, 'Awaiting Shop', 'In Shop', 'Anthony Casale', shop)
    log(2, 'In Shop', 'Awaiting Parts', tech, reqt)
    reqs = []
    bigreq = big is not None
    it = items(bigreq)
    num[0] += 1
    r = {'id': 'demo-%d-1' % w['n'], 'num': num[0], 'wo': w['n'], 'asset': w['a'], 'tech': tech, 'by': tech, 'note': '', 'at': reqt, 'items': it, 'demo': 1}
    r['total'] = round(sum(i['qty'] * i['cost'] for i in it), 2)
    reqs.append(r)
    out['wonotes']['demo-note-%d' % w['n']] = {'wo': w['n'], 'name': tech, 'text': 'Found the problem. Need %s. Requested through parts.' % it[0]['name'], 'at': reqt - 5 * 60000, 'demo': 1}
    r['status'] = 'Pending Approval' if bigreq else 'Requested'
    if kind == 'aw':
        if not bigreq:
            r['status'] = 'Requested'
        return reqs
    approve = bigreq and big != 'pending'
    if approve:
        r['approvedBy'] = 'Anthony Casale'
        r['approvedAt'] = int(reqt + (ordt - reqt) * 0.4)
    r['status'] = 'Ordered'
    r['orderedBy'] = R.choice(['Glen', 'Mancon Counter'])
    r['orderedAt'] = ordt
    log(3, 'Awaiting Parts', 'Parts On Order', r['orderedBy'], ordt)
    if R.random() < 0.75:
        eta = ordt + int(U(2, 9) * 24 * HR)
        r['eta'] = day(eta); r['etaBy'] = r['orderedBy']; r['etaAt'] = ordt + 10 * 60000
        r['etaLog'] = [{'eta': r['eta'], 'by': r['etaBy'], 'at': r['etaAt']}]
        if R.random() < 0.3:
            late = eta + int(U(2, 6) * 24 * HR)
            r['eta'] = day(late); r['etaAt'] = eta; r['etaLog'].append({'eta': r['eta'], 'by': r['etaBy'], 'at': eta})
    if kind == 'oo':
        return reqs
    r['status'] = 'Ready'; r['readyBy'] = r['orderedBy']; r['readyAt'] = avt
    log(4, 'Parts On Order', 'Parts Available', r['readyBy'], avt)
    if kind == 'pa':
        return reqs
    r['status'] = 'Picked Up'; r['pickedBy'] = tech; r['pickedAt'] = pickt
    log(5, 'Parts Available', 'In Shop', tech, pickt)
    log(6, 'In Shop', 'Closed', 'Anthony Casale', e)
    return reqs

cur = sorted([w for w in WO if w['s'] in ('Awaiting Parts', 'Parts On Order', 'Parts Available')], key=lambda w: w['d'])
kinds = {'Awaiting Parts': 'aw', 'Parts On Order': 'oo', 'Parts Available': 'pa'}
done = sorted([w for w in WO if w['s'] == 'Closed' and w.get('c', '') >= '2026-10-01' and w['k'] > 50 and ms(w['c']) - ms(w['d']) > 2 * 24 * HR], key=lambda w: w['n'])
R.shuffle(done)
done = done[:16]
bigs = {}
aw = [w for w in cur if w['s'] == 'Awaiting Parts']
if aw:
    bigs[aw[0]['n']] = 'pending'
oo = [w for w in cur if w['s'] == 'Parts On Order']
if oo:
    bigs[oo[0]['n']] = 'approved'
if done:
    bigs[done[0]['n']] = 'approved'
allreqs = []
for w in cur:
    allreqs += build(w, kinds[w['s']], bigs.get(w['n']))
for w in done:
    allreqs += build(w, 'done', bigs.get(w['n']))
for r in allreqs:
    out['preq'][r['id']] = r

# Partial receipts so the per-part view has examples. Uses its own random stream so the rest of the seed is unchanged.
R2 = random.Random(77)

def retotal(r):
    r['total'] = round(sum(i['qty'] * i['cost'] for i in r['items']), 2)

def fit(r, it, want):
    """Largest qty up to want that keeps the request under the approval limit."""
    q = want
    while q > 1:
        it['qty'] = q
        retotal(r)
        if r['total'] <= 950:
            return q
        q -= 1
    it['qty'] = 1
    retotal(r)
    return 1

def rc(it, q, by, at):
    it.setdefault('rlog', []).append({'q': q, 'by': by, 'at': int(at)})

plain = lambda st: sorted([r for r in out['preq'].values() if r['status'] in st and not r.get('approvedAt') and 'orderedAt' in r], key=lambda r: r['wo'])
oo = plain(('Ordered',))
cheap = sorted(oo, key=lambda r: r['total'])
case_a = cheap[0] if cheap else None
multi = [r for r in oo if len(r['items']) > 1 and r is not case_a]
case_b = multi[0] if multi else None
case_c = [r for r in oo if r is not case_a and r is not case_b][:1]
for r in [x for x in (case_a, case_b) if x] + case_c:
    o = r['orderedAt']
    t1, t2 = o + (NOWMS - o) * 0.3, o + (NOWMS - o) * 0.6
    it = r['items'][0]
    if r is case_a:
        q = fit(r, it, 5)
        rc(it, q - 1, r['orderedBy'], t1)
    elif r is case_b:
        rc(it, it['qty'], r['orderedBy'], t1)
        it2 = r['items'][1]
        q = fit(r, it2, 4)
        rc(it2, max(1, q // 2), r['orderedBy'], t2)
    else:
        q = fit(r, it, 3)
        rc(it, 1, r['orderedBy'], t1)
        if q > 2:
            rc(it, 1, r['orderedBy'], t2)
rd = plain(('Ready', 'Picked Up'))
for r in rd[:3]:
    it = r['items'][0]
    q = fit(r, it, 4)
    first = max(1, q // 2)
    rc(it, first, r['orderedBy'], r['orderedAt'] + (r['readyAt'] - r['orderedAt']) * 0.45)
    rc(it, q - first, r['readyBy'], r['readyAt'])
json.dump(out, open('demo_seed.json', 'w'), separators=(',', ':'))
print(len(out['preq']), 'requests,', len(out['wolog']), 'status changes,', len(out['wonotes']), 'notes')
