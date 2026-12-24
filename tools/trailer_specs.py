# Fills Type, Sub type and the size fields (gvwr, capacity, length, width, axles, hitch) on trailers.
# Run: python3 tools/trailer_specs.py [review.xlsx]   (edits vehicles.json in place, rerunnable from a git checkout)
import json, re, sys, collections
V = json.load(open('data/vehicles.json')); T = json.load(open('data/tags.json'))['assets']
g = lambda x, k: str(x.get(k) or '').strip()
def num(s): return int(s.replace(',', ''))
def spec(x):
    mk, mo, ty, sb = g(x, 'make'), g(x, 'model'), g(x, 'type'), g(x, 'subType'); M = mo.upper(); MK = mk.upper(); a = x['asset']
    r = {}; flags = []
    def out(type_, conf, why, **kw):
        r.update(kw); r['type'] = type_; r['conf'] = conf; r['why'] = why; return r
    mlen = re.match(r"^(\d+)'", sb); exlen = int(mlen.group(1)) if mlen else None
    mpay = re.search(r'([\d,]+) lb Payload', sb) or re.search(r'([\d,]+) ?lb Payload', sb)
    mgv = re.search(r'([\d,]+) GVWR', sb)
    if 'WELLS' in MK:
        if M == 'CW1622-102':
            return out('Enclosed Trailer', 'Confirmed', 'Wells Cargo Cargo Wagon 7 x 16, 7,700 lb GVWR, two 3,500 lb axles (dealer and manufacturer listings).', gvwr=7700, length=16, width=84, axles=2, hitch='Bumper Pull')
        if M == 'CW2022-102':
            return out('Enclosed Trailer', 'Likely', 'Same Cargo Wagon line as the CW1622-102, 7 ft wide and tandem. Length matches the 20 ft already entered. GVWR for this model was not found.', length=20, width=84, axles=2)
        if M == 'WHD716T2':
            w = 'Wagon HD 7 x 16 tandem, 7,000 lb GVWR, 4,645 lb payload (dealer listing).'
            ln = 16
            if exlen and exlen != 16: w += " Entered as %d' but the model is a 16 ft body, so the entered length was kept. Check the unit." % exlen; ln = exlen
            return out('Enclosed Trailer', 'Confirmed' if ln == 16 else 'Likely', w, gvwr=7000, capacity=4645, length=ln, width=84, axles=2, hitch='Bumper Pull')
        if M == 'RF7X162':
            return out('Enclosed Trailer', 'Likely', 'Road Force 7 x 16 with 2 axles (the same code style on a dealer list reads RF6X121 as 6 x 12, 1 axle). 7,000 lb is the Road Force 7 x 16 tandem rating.', gvwr=7000, length=16, width=84, axles=2)
        if M == 'WSVG612S':
            return out('Enclosed Trailer', 'Likely', 'Read as 6 ft wide by 12 ft long. The 12 ft matches what was already entered. GVWR and axles need the plate.', length=12, width=72)
    if 'AIR' in MK:
        if M == 'UT16-12':
            return out('Drop Deck Trailer', 'Confirmed', 'Air-Tow UT16-12, 16 ft deck including ramp, 75 in deck, 12,000 lb capacity, 16,210 lb GVWR, tandem (dealer listings).', gvwr=16210, capacity=12000, length=16, width=75, axles=2, hitch='Bumper Pull')
        if M == 'UT12-10':
            return out('Drop Deck Trailer', 'Confirmed', 'Air-Tow UT12-10, 12 ft deck, 75 in deck, 10,000 lb capacity. The 13,500 lb GVWR is the figure already entered (about 3,500 lb empty plus 10,000).', gvwr=13500, capacity=10000, length=12, width=75, axles=2, hitch='Bumper Pull')
        if 'FLEX' in M:
            return out('Drop Deck Trailer', 'From description', "Size and 7,000 lb come from the existing sub type. It does not say whether 7,000 is capacity or GVWR, so it is stored as capacity.", capacity=7000, length=12, width=72)
    if 'JLG' in MK and M == '7612':
        return out('Drop Deck Trailer', 'Confirmed', 'JLG Triple-L 7612, 12 ft by 6 ft deck, 7,000 lb deck capacity, tandem axle (JLG and dealer listings). GVWR is not published.', capacity=7000, length=12, width=72, axles=2)
    if 'BIG TEX' in MK:
        if M.startswith('14FT'):
            return out('Tilt Equipment Trailer', 'Confirmed', 'Big Tex 14FT heavy duty full tilt bed, 14,000 lb GVWR, 83 in wide, tandem, bumper pull (manufacturer listing).', gvwr=14000, length=int(re.search(r'-(\d+)', M).group(1)), width=83, axles=2, hitch='Bumper Pull')
        if 'TILT' in M:
            return out('Tilt Trailer', 'From description', "Length from the model name.", length=int(re.match(r"(\d+)", M).group(1)))
        if M.startswith('22PH'):
            return out('Equipment Trailer', 'Likely', 'Big Tex PH models are pintle hitch and the 14PH and 22GN lines are 102 in wide. Length and GVWR need the plate.', width=102, hitch='Pintle')
    if 'TEXAS' in MK:
        m = re.match(r'^EQ(\d{2})(\d{2})(GV)?B?$', M)
        if m:
            ln = int(m.group(1)); w = 'Read as EQ, length in feet, then GVWR in thousands of pounds. Payload on the matching units already entered fits that GVWR.'
            if exlen and exlen != ln: w += " Entered as %d' on this unit, so the entered length was kept." % exlen; ln = exlen
            kw = dict(gvwr=int(m.group(2)) * 1000, length=ln)
            if mpay: kw['capacity'] = num(mpay.group(1))
            elif re.search(r'([\d,]+) lb Payload', g(x, 'subType')): pass
            return out('Equipment Trailer', 'Likely', w + (' GV in the code is not decoded.' if m.group(3) else ''), **kw)
        m = re.match(r'^FB(\d{2})(\d{2})(GVB|GV|BAB|B)$', M)
        if m:
            if M == 'FB2524B':
                return out('Flatbed Trailer', 'Likely', "Entered as 20 ft and 25,900 lb GVWR, which were kept. The model code reads 24 ft, so the length needs a look.", gvwr=25900, length=20)
            if M == 'FB2540GVB':
                return out('Flatbed Trailer', 'Likely', 'Read as 25k GVWR and 40 ft. A same maker 8 x 40 gooseneck flatbed lists 25,990 lb GVWR, 102 in wide.', gvwr=25990, length=40, width=102, hitch='Gooseneck')
            if M == 'FB3040GVB':
                return out('Flatbed Trailer', 'Likely', 'Read as 30k GVWR and 40 ft. Gooseneck is inferred from the 40 ft length and the same code style as FB2540GVB.', gvwr=30000, length=40, hitch='Gooseneck')
            if M == 'FB2514B':
                return out('Flatbed Trailer', 'Needs lookup', 'The code does not read cleanly (25k GVWR with a 14 ft length is unlikely). Needs the plate.')
            return out('Flatbed Trailer', 'Likely', 'Read as FB, GVWR in thousands of pounds, then length in feet. 27k at 20 ft matches the maker\'s 27k lowboy with a 20 ft base.', gvwr=int(m.group(1)) * 1000, length=int(m.group(2)))
        m = re.match(r'^UT(\d)(\d{2})(\d{2})(GV)?$', M)
        if m:
            gv = {'35': 3500, '70': 7000, '10': 10000}.get(m.group(3))
            kw = dict(width=int(m.group(1)) * 12, length=int(m.group(2)))
            if gv: kw['gvwr'] = gv
            w = 'Read as UT, width in feet, length in feet, then GVWR.'
            if exlen: w += " The %d ft length matches what was entered." % exlen if exlen == kw['length'] else " Entered as %d' on this unit." % exlen
            return out('Utility Trailer', 'Likely', w + ' This pattern could not be confirmed with the maker, so check against the plate.', **kw)
        if 'MOWING' in M:
            kw = {}
            if 'TANDEM' in sb.upper(): kw['axles'] = 2
            return out('Mower Trailer', 'From description', 'Model name.' + (' Tandem from the sub type.' if kw else ''), **kw)
        m = re.match(r"^(\d+)'? ?(FLAT )?TRAILER$", M)
        if m: return out('Flatbed Trailer' if m.group(2) else 'Trailer', 'From description', 'Length from the model name.', length=int(m.group(1)))
        if M == 'ENCLOSED TRAILER': return out('Enclosed Trailer', 'From description', 'Length from the sub type.', **({'length': exlen} if exlen else {}))
    if 'CARMATE' in MK:
        return out('Enclosed Trailer', 'Likely', 'Cargo Mate Eliminator EL8528TA5 read as 8.5 ft wide, 28 ft long, tandem axle. GVWR needs the plate.', width=102, length=28, axles=2)
    if 'EXISS' in MK and '7400GN' in M:
        return out('Horse Trailer', 'Likely', 'Exiss 7400 GN is a 7 ft wide gooseneck with tandem 6,000 lb torsion axles and is listed at 9,995 lb GVWR. Length varies by floor plan.', gvwr=9995, width=84, axles=2, hitch='Gooseneck')
    if 'ROCK SOLID' in MK:
        return out('Enclosed Trailer', 'Likely', 'From the model name, 8.5 x 24 tandem. Rock Solid sells this size at both 7,000 and 10,000 lb GVWR, so GVWR is left blank.', width=102, length=24, axles=2, hitch='Bumper Pull')
    if 'SUN COAST' in MK and 'PRESSURE' in (ty + sb).upper():
        return out('Pressure Washer Trailer', 'Per Drew', 'Flat trailer with a water tank and a pressure washer. The 8 ft length is Drew\'s estimate, so measure one.', length=8)
    if 'SUN COAST' in MK and exlen:
        return out('Enclosed Trailer', 'From description', 'Length from the existing sub type.', length=exlen)
    if 'WANCO' in MK and 'WVTM' in M:
        return out('Message Board Trailer', 'Likely', 'Wanco WVTM mini matrix message board, 152 in long (manufacturer spec), about 1,800 lb.', length=12.7)
    if 'WANCO' in MK and 'CAMERA' in M: return out('Camera Trailer', 'From description', 'Model name.')
    if 'K&K' in MK: return out('Arrow Board Trailer', 'From description', 'Model name.')
    if 'MWI' in MK: return out('Pump Trailer', 'From description', 'Model name.')
    if ('CONTINENTAL' in MK and 'BOAT' in (M + ty + sb).upper()) or 'TRAILSTAR' in MK:
        kw = {}
        if M == 'EC312-1200': kw['capacity'] = 1200
        return out('Boat Trailer', 'From description' if not kw else 'Likely', 'Model name.' + (' The 1200 in the model matches the 1,200 lb net load capacity listed for the Continental C412-1200.' if kw else ''), **kw)
    if 'PACE' in MK or 'FOREST' in MK:
        return out('Enclosed Trailer', 'From description', 'Length from the existing sub type.', **({'length': exlen} if exlen else {}))
    if 'DIVE' in M: return out('Dive Trailer', 'From description', 'Model name.')
    if 'MOBILE STAGE' in M: return out('Stage Trailer', 'From description', 'Model name.')
    if 'COMMUNICATIONS' in MK: return out('Communications Trailer', 'From description', 'Make name.')
    if 'BRUDER' in MK: return out('Water Tank Trailer', 'From description', '7,000 gallon tank from the model name.', sub='7,000 Gal Tank')
    return None
def axtxt(n): return {1: 'Single Axle', 2: 'Tandem Axle', 3: 'Triple Axle'}.get(n, '')
def fw(w):
    if w % 12 == 0: return "%d'" % (w // 12)
    if w == 102: return "8.5'"
    return '%d"' % w
def sub(r, old):
    if r.get('sub'): return r['sub']
    p = []
    L = r.get('length'); W = r.get('width')
    lt = ("%g'" % L) if L else ''
    if W and L: p.append('%s x %s' % (fw(W), lt))
    elif L: p.append(lt + ' Long')
    elif W: p.append(fw(W) + ' Wide')
    d = []
    if r.get('gvwr'): d.append('{:,} lb GVWR'.format(r['gvwr']))
    if r.get('capacity'): d.append('{:,} lb Capacity'.format(r['capacity']))
    if r.get('axles'): d.append(axtxt(r['axles']))
    if r.get('hitch') and r['hitch'] != 'Bumper Pull': d.append(r['hitch'])
    s = p[0] if p else ''
    if d: s = (s + ' - ' if s else '') + ', '.join(d)
    if r.get('type') == 'Boat Trailer' and old and s: return old + ' - ' + s
    return s or old
rows = []; cnt = collections.Counter()
for x in V:
    if 'Trailer' not in T.get(x['asset'], []) or g(x, 'status').startswith('Retired'): continue
    old = (g(x, 'type'), g(x, 'subType'))
    r = spec(x)
    if not r: rows.append([x['asset'], g(x, 'year'), g(x, 'make'), g(x, 'model'), old[0], old[1], old[0], old[1], '', '', '', '', '', '', 'Not decoded', 'No usable model or description.']); cnt['Not decoded'] += 1; continue
    for k in ('gvwr', 'capacity', 'length', 'width', 'axles', 'hitch'):
        if k in r: x[k] = r[k]
    x['type'] = r['type']; x['subType'] = sub(r, old[1]); x['specSrc'] = r['conf']
    cnt[r['conf']] += 1
    rows.append([x['asset'], g(x, 'year'), g(x, 'make'), g(x, 'model'), old[0], old[1], x['type'], x['subType'], r.get('gvwr', ''), r.get('capacity', ''), r.get('length', ''), r.get('width', ''), r.get('axles', ''), r.get('hitch', ''), r['conf'], r['why']])
json.dump(V, open('data/vehicles.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(rows), dict(cnt))
if len(sys.argv) > 1:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    order = {'Confirmed': 0, 'Likely': 1, 'From description': 2, 'Per Drew': 3, 'Needs lookup': 4, 'Not decoded': 5}
    rows.sort(key=lambda r: (order[r[14]], r[2], r[3]))
    wb = Workbook(); ws = wb.active; ws.title = 'Trailer Specs'
    ws.append(['Asset', 'Year', 'Make', 'Model', 'Type before', 'Sub type before', 'Type now', 'Sub type now', 'GVWR (lb)', 'Capacity (lb)', 'Length (ft)', 'Width (in)', 'Axles', 'Hitch', 'Confidence', 'How I read it'])
    for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='2F4B6E')
    for r in rows: ws.append(r)
    for i, w in enumerate([10, 7, 18, 28, 22, 26, 24, 50, 11, 13, 11, 11, 7, 12, 16, 100], 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions; wb.save(sys.argv[1])
