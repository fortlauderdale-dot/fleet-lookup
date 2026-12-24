# Builds a review workbook that maps every Collective Data class code to a proposed group and tag.
import json, re, collections, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
V = json.load(open('data/vehicles.json')); TG = json.load(open('data/tags.json'))['assets']
g = lambda x, k: str(x.get(k) or '')
def base(cc): return re.sub(r'\s*\(Nrc\)', '', cc, flags=re.I).strip()
def num(cc):
    m = re.match(r'(\d+)([A-Z0-9]*)', cc); return (int(m.group(1)), m.group(2)) if m else (None, '')
def group(cc, cat):
    n, s = num(cc)
    if cc.startswith('Compressor') or (not cc and cat in ('Fleet Tools & Equipment',)): return 'Shop Equipment', 'Shop Equipment'
    if n is None: return 'Unclassified', ''
    if n in (2, 8, 11, 15): return 'Police Patrol', 'Marked'
    if n in (3, 17, 18): return 'Police Unmarked and Special', 'Unmarked'
    if n == 14: return 'Police K9', 'K9'
    if n in (0,) or cc.startswith('12A') or cc.startswith('12D'): return 'Cars and Sedans', ''
    if n in (5, 33) or cc.startswith('12B'): return 'SUVs', ''
    if n in (6, 20, 21, 22, 74) or (n == 23 and s[:1] == 'A') or cc.startswith('12E') or cc.startswith('12F') or n in (78,) : 
        return ('Fire Command' if n in (76, 78) else 'Pickups'), ('Fire Command' if n in (76, 78) else '')
    if n == 76: return 'Fire Command', 'Fire Command'
    if n in (30, 31, 32) or cc.startswith('12C') or cc.startswith('12G'): return 'Vans', ''
    if n == 22 and s[:1] == 'B' or (n == 23 and s[:1] in 'BE') or (n == 24 and s[:1] in 'AF'): return 'Utility and Box Trucks', ''
    if n == 23 or n == 24 or n == 25 or n == 26:
        l = s[:1]
        if cc.startswith('24E'): return 'Vac Trucks and Sweepers', 'Vac Truck'
        if l == 'C' or l == 'D' and n == 23: return 'Dump Trucks', ''
        if l == 'B': return 'Flatbed Trucks', ''
        if l in 'DFH' and n in (24, 25, 26): return 'Aerials, Cranes and Specialty Trucks', ''
        if cc.startswith('26E'): return 'Heavy Trucks', 'Heavy Truck'
        return 'Heavy Trucks', 'Heavy Truck'
    if n == 28: return 'Buses', 'Heavy Truck'
    if n in (38, 41): return 'Vac Trucks and Sweepers', 'Vac Truck' if n == 38 else 'Sweeper'
    if n in (40,): return 'Heavy Trucks', 'Heavy Truck'
    if n in (51, 52, 48, 57): return 'Aerials, Cranes and Specialty Trucks', ''
    if n in (43, 44, 46, 53, 54, 55, 56, 58): return 'Heavy Equipment and Tractors', ''
    if n in (59, 60, 61, 63, 65): return 'Mowers and Turf', 'Mower'
    if n == 64: return 'Mowers and Turf', ''
    if n in (7, 62, 66, 75): return 'Carts and ATVs', ''
    if n == 67: return 'Golf Carts', ''
    if n == 68: return 'Beach Equipment', 'Beach'
    if n in (70, 71, 73): return 'Fire Apparatus', 'Fire Apparatus'
    if n == 72: return 'Ambulances', 'Ambulance'
    if 80 <= n <= 87 or n == 29: return 'Trailers', 'Trailer'
    if n == 92: return 'Department Owned', ''
    return 'Unclassified', ''
rows = collections.defaultdict(lambda: {'n': 0, 'nrc': 0, 'cat': collections.Counter(), 'fema': collections.Counter(), 'type': collections.Counter(), 'blankfema': 0})
for x in V:
    cc = g(x, 'classCode'); b = base(cc); r = rows[b]
    r['n'] += 1; r['nrc'] += 'nrc' in cc.lower() or bool(re.match(r'\d+[A-Z0-9]*X', cc))
    r['cat'][g(x, 'category')] += 1; r['type'][g(x, 'type')] += 1
    if g(x, 'fema'): r['fema'][g(x, 'fema')] += 1
    else: r['blankfema'] += 1
wb = Workbook(); H = Font(bold=True, color='FFFFFF'); HF = PatternFill('solid', fgColor='2F4B6E')
def sheet(ws, head, data, widths):
    ws.append(head)
    for c in ws[1]: c.font = H; c.fill = HF; c.alignment = Alignment(wrap_text=True, vertical='center')
    for d in data: ws.append(d)
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
ws = wb.active; ws.title = 'Class Code Map'
data = []
for b in sorted(rows):
    r = rows[b]; grp, tag = group(b, r['cat'].most_common(1)[0][0])
    fm = r['fema'].most_common(3)
    data.append([b or '(blank)', r['n'], grp, tag, ', '.join('%s (%d)' % kv for kv in r['cat'].most_common(3)),
                 ', '.join('%s (%d)' % kv for kv in fm), r['blankfema'], 'Yes' if len(r['fema']) > 1 else ''])
sheet(ws, ['Class code (without NRC marker)', 'Vehicles', 'Proposed group', 'Proposed kind tag', 'Categories used today', 'FEMA codes used today', 'Vehicles with no FEMA code', 'Mixed FEMA codes'], data, [52, 10, 34, 18, 60, 36, 14, 12])
ws2 = wb.create_sheet('Category Map'); cm = collections.defaultdict(collections.Counter)
for x in V:
    cm[g(x, 'category')][group(base(g(x, 'classCode')), g(x, 'category'))[0]] += 1
data = [[c, sum(k.values()), ', '.join('%s (%d)' % kv for kv in k.most_common())] for c, k in sorted(cm.items(), key=lambda kv: -sum(kv[1].values()))]
sheet(ws2, ['Category today', 'Vehicles', 'Proposed groups these vehicles fall in'], data, [42, 10, 110])
ws3 = wb.create_sheet('Vehicles To Review'); data = []
catgrp = {}  # most common category per proposed group = the category the group would use
gc = collections.defaultdict(collections.Counter)
for x in V: gc[group(base(g(x, 'classCode')), g(x, 'category'))[0]][g(x, 'category')] += 1
for x in V:
    cc = g(x, 'classCode'); gp, tag = group(base(cc), g(x, 'category'))
    if g(x, 'status').startswith('Retired'): continue
    data.append([x['asset'], g(x, 'year'), g(x, 'make'), g(x, 'model'), g(x, 'status'), g(x, 'category'), g(x, 'type'), g(x, 'classCode'), g(x, 'fema'), ', '.join(TG.get(x['asset'], []))])
sheet(ws3, ['Asset', 'Year', 'Make', 'Model', 'Status', 'Category', 'Type', 'Class code', 'FEMA', 'Tags'], data, [10, 7, 14, 18, 16, 32, 26, 44, 8, 70])
wb.save(sys.argv[1])
tot = collections.Counter(group(base(g(x, 'classCode')), g(x, 'category'))[0] for x in V)
print(len(rows), 'base class codes'); print(sorted(tot.items(), key=lambda kv: -kv[1]))
print(sum(1 for x in V if not g(x, 'fema')), 'blank fema')

# FEMA review sheet
FD = {'8013':'Air compressor','8041':'Ambulance','8070':'Automobile (people)','8072':'Automobile, police (patrol, per mile)','8073':'Automobile, police (idle, per hour)','8076':'SUV, mid size','8077':'SUV, full size','8087':'ATV','8147':'Boat, rescue raft','8158':'Sweeper, pavement','8182':'Bus','8271':'Bucket, clamshell','8280':'Excavator (45 HP)','8281':'Excavator (90 HP)','8300':'Forklift 6,000 lb','8302':'Forklift 17,500 lb','8313':'Generator, diesel','8332':'Grader','8401':'Loader, wheel tractor','8431':'Paver, asphalt','8440':'Striper','8487':'Aerial lift, truck mounted','8496':'Crane, truck mounted','8503':'Crane, all terrain','8540':'Loader, skid steer','8573':'Loader-backhoe','8590':'Trailer, rear dump','8600':'Trailer, equipment','8603':'Trailer, equipment (heavy)','8629':'Stump grinder','8630':'Sprayer, seed','8637':'Trailer, bottom dump','8638':'Beach sand rake','8651':'Trencher','8692':'Fire truck, water tender','8700':'Flatbed 4x2 15K GVW diesel','8701':'Flatbed 4x2 25K GVW gas','8701.1':'Flatbed 4x2 25K GVW diesel','8709':'Trailer, semi enclosed','8713':'Sewer cleaner (jetter)','8714':'Sewer cleaning vacuum truck','8720':'Dump truck 7 CY','8722':'Dump truck 12 CY','8745':'Van, cargo (large)','8747':'Van, passenger (large)','8748':'Van, small cargo','8749':'Van, small passenger','8750':'Vehicle, small','8753':'Vehicle, recreational','8755':'Golf cart','8773':'Welder, portable','8790':'Truck tractor','8800':'Pickup, any size','8801':'Pickup 4x2 1/2 ton','8802':'Pickup 4x2 1 ton','8803':'Pickup 4x2 1 1/4 ton','8804':'Pickup 4x2 1 1/2 ton','8806':'Pickup 4x4 3/4 ton','8840':'Service truck','8841':'Fuel truck','8842':'Mobile command center trailer'}
ws4 = wb.create_sheet('FEMA Review'); fm = collections.defaultdict(collections.Counter)
for x in V:
    if g(x, 'fema'): fm[g(x, 'fema')][group(base(g(x, 'classCode')), g(x, 'category'))[0]] += 1
data = [[k, FD.get(k, 'Not found in the 2025 schedule excerpt, check by hand'), sum(c.values()), ', '.join('%s (%d)' % kv for kv in c.most_common())] for k, c in sorted(fm.items())]
sheet(ws4, ['FEMA code', 'FEMA 2025 description', 'Vehicles', 'Groups of the vehicles carrying this code'], data, [10, 48, 10, 120])
ws5 = wb.create_sheet('FEMA Suspects'); data = []
for x in V:
    f = g(x, 'fema')
    if not f or g(x, 'status').startswith('Retired'): continue
    gp = group(base(g(x, 'classCode')), g(x, 'category'))[0]; c = fm[f]; top, n = c.most_common(1)[0]
    if gp != top and c[gp] / sum(c.values()) < 0.2:
        data.append([x['asset'], g(x, 'year'), g(x, 'make'), g(x, 'model'), g(x, 'classCode'), f, FD.get(f, ''), gp, 'Most vehicles with this code are ' + top])
sheet(ws5, ['Asset', 'Year', 'Make', 'Model', 'Class code', 'FEMA code now', 'FEMA description', 'This vehicle is', 'Why it looks off'], data, [10, 7, 14, 18, 44, 10, 36, 30, 50])
wb.save(sys.argv[1]); print(len(data), 'FEMA suspects')
