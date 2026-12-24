#!/usr/bin/env python3
"""Build pm.json from the Collective Data PM Service Report export.
Usage: python3 tools/build_pm.py PM_Service_Report.xlsx
Each item row is [asset, template, options, miles, hours, months, lastMeter, dueMeter,
meterLeft, dueDate, meterType, scheduleType, lastWO, lastWODate, triggerCount, placeholder, description, original service, merged]."""
import sys, json, re, datetime, collections
import openpyxl

src = sys.argv[1]
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
rows = list(wb.active.iter_rows(values_only=True))
hdr, rows = rows[0], rows[1:]

def iso(d):
    return d.strftime('%Y-%m-%d') if isinstance(d, datetime.datetime) else ''

def parse_opts(o):
    o = (o or '').strip()
    mi = hr = mo = 0
    if o.startswith('Date ='):
        return 0, 0, 0
    m = re.search(r'(\d+)\s*mi', o)
    if m: mi = int(m.group(1))
    m = re.search(r'(\d+)\s*hr', o)
    if m: hr = int(m.group(1))
    m = re.search(r'(\d+)\s*Months?', o)
    if m: mo = int(m.group(1))
    m = re.search(r'(\d+)\s*Years?', o)
    if m: mo = int(m.group(1)) * 12
    return mi, hr, mo

run = None
items = []
for r in rows:
    if not r[1]:
        continue
    asset, _, desc = r[1].partition(':')
    asset = asset.strip()
    due = r[2] if isinstance(r[2], datetime.datetime) else None
    if run is None and due and isinstance(r[8], (int, float)):
        run = due - datetime.timedelta(days=int(r[8]))
    ph = 1 if r[0] == 'Department Owned PM Placeholder' else 0
    mi, hr, mo = parse_opts(r[5])
    dm = r[10] if isinstance(r[10], (int, float)) else 0
    ml = r[3] if isinstance(r[3], (int, float)) else None
    if ml is not None and ml >= 1000000: ml = None
    if dm >= 99999990 or dm == 0: dm = None
    if not (mi or hr): dm = None; ml = None
    lm = r[6] if isinstance(r[6], (int, float)) else None
    wo = ''; wod = ''
    if r[17]:
        m = re.match(r'#(\d+)-(\d\d)/(\d\d)/(\d{4})', r[17])
        if m: wo = m.group(1); wod = '%s-%s-%s' % (m.group(4), m.group(2), m.group(3))
    opts = (r[5] or '').strip()
    if opts.startswith('Date ='): opts = 'Placeholder'
    items.append([asset, r[0], opts, mi, hr, mo, lm, dm, ml, iso(due), r[9] or '', r[11] or '', wo, wod, r[16] or 0, ph, desc.strip()])

# Regroup into the PM services decided with Drew (tools/pm_groups.json). The original service name stays in item[17].
# When one vehicle ends up with two rows in the same new service, the row with an interval and the soonest due date stays and the rest are
# marked merged in item[18]. The app hides merged rows and lists them under Consistency Checks.
import os
G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pm_groups.json')))
GM = {o: n for n, l in G['groups'].items() for o in l}
def norm_opts(o):
    o = re.sub(r'(\d+)\s*Years?', lambda m: '%d Months' % (int(m.group(1)) * 12), o)
    return o
for it in items:
    it.extend(['', 0])
    if it[15]: continue
    orig = it[1]; it[1] = GM.get(orig, orig); it[17] = orig if it[1] != orig else ''
    it[2] = norm_opts(it[2])
seen = collections.defaultdict(list)
for it in items:
    if not it[15]: seen[(it[0], it[1])].append(it)
for k, l in seen.items():
    if len(l) > 1:
        l.sort(key=lambda x: (0 if x[2] else 1, x[9] or '9999'))
        for x in l[1:]: x[18] = 1

# template standards: most common options string, accepted variants (10 or more items)
by = collections.defaultdict(collections.Counter)
for it in items:
    if not it[15] and not it[18]: by[it[1]][it[2]] += 1
tpls = {}
for t, c in by.items():
    std = c.most_common(1)[0][0]
    ok = [o for o, n in c.items() if n >= 10 and o != std]
    tpls[t] = {'std': std, 'ok': ok}
frm = collections.defaultdict(collections.Counter)
for it in items:
    if it[17] and not it[18]: frm[it[1]][it[17]] += 1
for t, o in list(G.get('set', {}).items()) + list(G.get('empty', {}).items()):
    tpls[t] = dict(o)
for t in tpls:
    if frm.get(t): tpls[t]['from'] = dict(frm[t])
out = {'tagrules': G.get('tagRules', {}), 'run': run.strftime('%Y-%m-%d'), 'source': src.split('/')[-1], 'tpls': tpls, 'items': items}
json.dump(out, open('data/pm.json', 'w'), separators=(',', ':'))
print(len(items), 'items', len(tpls), 'templates, run', out['run'])
