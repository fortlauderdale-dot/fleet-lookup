# Organizes battery and battery core rows in inventory.json. Run after clean_inventory.py:
#   python3 tools/clean_batteries.py ["Battery Review.xlsx"]
# Part is Battery or Battery Core. Spec holds the cell or size code (CR2032, ETX14, 6 V, Ah, pack). Model or Variant holds ONE Battery Type
# (Standard, Heavy Duty, AGM, Deep Cycle, Gel, Sealed Lead Acid, Lithium, Alkaline). Use (bu) is one of Marine, Lawn & Garden, Trailer, Lift, Auxiliary, Powersport, Hybrid / EV, Coin Cell. Non battery items that were filed under Batteries move to Electrical.
import json, re, sys
I = json.load(open('data/inventory.json'))
NOT = r'CABLE|CHARGER|WASHER|SWITCH|BOLT|STRAP|\bBOX\b|\bLUG\b|CLEANER|PROTECT|CONNECTOR|TERMINAL|HOLD DOWN|HOLDDOWN|DOWN HOLD|TRAY|LIGHT|MAINT|JUMP|CLAMP|DISCONN|SENSOR|CONTACTOR|RELAY|COVER|\bNUT\b|\bROD\b|FUSE|BLOCK|REGULATOR|SOLENOID|BLOWER|LATCH|SEALER|ELEC BATTERY|HOLD DOWN'
def title(s): return ' '.join(w if re.search(r'\d', w) or w in ('HD', 'AGM', 'EV', 'AA', 'AAA') else w.capitalize() for w in s.split())
# Interstate item prefixes (series meaning from Interstate's catalog; HD and AGM7 codes read from the item number)
def interstate(i):
    m = re.match(r'^IB(MTX|MTP|MT|SMT|SRM|SP|SM|M)?(\d+[A-Z]?)', i)
    return m
def parse(x):
    i = x['i'].upper(); raw = (x.get('d') or '').upper()
    d = raw.replace('AMG', 'AGM'); d = re.sub(r'GROUPAGM', 'GROUP AGM', d); d = re.sub(r'(\d)(AGM|GROUP|GRP)', r'\1 \2', d)
    d = re.sub(r'^(BATTERY|BATTERIES)[;, ]*', '', d).strip()
    t = []; grp = ''; cca = ''; volt = ''; ah = ''; conf = 'From description'; left = d
    def cut(rx):
        nonlocal left
        m = re.search(rx, left)
        if m: left = (left[:m.start()] + ' ' + left[m.end():])
        return m
    m = cut(r'\b(\d{1,3}[A-Z]{0,3})\s*(?:GROUP|GRP|GP)\b') or cut(r'\b(?:GROUP|GRP)\s*([A-Z0-9/\-]+)') or cut(r'\bBCI\s*(\d{2,3}[A-Z]?)\b')
    if m: grp = m.group(1)
    m = cut(r'\b(\d{3,4})\s*CCA\b') or cut(r'\bCCA\s*(\d{3,4})\b'); cca = m.group(1) if m else ''
    m = cut(r'\b(\d{1,2}(?:\.\d+)?)\s*(?:V\b|VOLT)'); volt = m.group(1) if m else ''
    m = cut(r'\b(\d+(?:\.\d+)?)\s*AH\b'); ah = m.group(1) if m else ''
    cut(r'\b(\d)YR WTY\b|\b36MO\b')
    cell = ''
    m = re.search(r'\b(CR-?\d{4}|A23|357)\b', d) or re.search(r'(CR\d{4})', i)
    if m: cell = m.group(1).replace('-', '')
    if re.fullmatch(r'AAA?', d.strip()): cell = d.strip(); ctype0 = ['Alkaline']
    else: ctype0 = []
    pw = re.search(r'\b([YE]TX\d+[A-Z\-]*|YTZ\d+S?)\b', d) or re.search(r'(RBAETX\d+|ETX\d+[A-Z]?|YTZ\d+S?)', i)
    if pw: cell = pw.group(1)
    def has(rx):
        return re.search(rx, d) is not None
    ctype = list(ctype0)
    if has(r'\bAGM\b'): ctype.append('AGM'); cut(r'\bAGM\b')
    if has(r'\bGEL\b'): ctype.append('Gel'); cut(r'\bGEL\b')
    if has(r'LITHIUM'): ctype.append('Lithium'); cut('LITHIUM')
    if has(r'ALKALINE'): ctype.append('Alkaline'); cut('ALKALINE')
    if has('SEAL LD ACID'): ctype.append('Sealed Lead Acid'); cut('SEAL LD ACID')
    if has(r'\bWET\b|FLOODED'): ctype.append('Flooded'); cut(r'\bWET\b|FLOODED')
    if has(r'\bDRY\b'): cut(r'\bDRY\b')
    ser = interstate(i)
    if ser:
        s = ser.group(1) or ''
        if not grp and s in ('MT', 'MTP', 'MTX', 'SMT', 'M', '') and not re.search(r'H\d$', i): grp = ser.group(2); conf = 'Likely, from item number'
        if s == 'MTX' and 'AGM' not in ctype: ctype.append('AGM'); conf = 'Likely, from item number'
        if s in ('MT', 'MTP') and not ctype: ctype.append('Flooded'); conf = 'Likely, from item number'
    im = re.match(r'^IBMT[PX]?(\d+R?)(?:H\d)?$', i)
    if im and not grp: grp = im.group(1); conf = 'Likely, from item number'
    im = re.match(r'^IBGC(\d+)', i)
    if im and not grp: grp = 'GC' + im.group(1)
    im = re.match(r'^ACD(\d{2}[A-Z]?)AGM$', i)
    if im and not grp: grp = im.group(1)
    im = re.match(r'^MCBBAGM(\d{2}[A-Z]?)', i) or re.match(r'^FDBAGM(H\d)', i)
    if im and not grp: grp = im.group(1)
    if re.search(r'AGM', i) and 'AGM' not in ctype and not i.endswith('CORE'): ctype.append('AGM'); conf = 'Likely, from item number'
    im = re.match(r'^MCBBXT(\d{2})(\d{3})$', i)
    if im:
        if not grp: grp = im.group(1)
        if not cca: cca = im.group(2)
        conf = 'Likely, from item number'
    if i == 'ADV49H8': grp = '49/H8'
    if i == 'IBMTP94RH7' and not grp: grp = '94R'
    if i.startswith('IB') and re.search(r'HD$', i): hd = True; conf = 'Likely, from item number'
    else: hd = False
    if i.startswith('IB') and 'AGM7' in i and 'AGM' not in ctype: ctype.append('AGM')
    if 'OPTI' in d and 'AGM' not in ctype and 'GEL' not in raw.replace('GEL', 'x'): pass
    if 'REDTOP' in d: ctype = [c for c in ctype if c != 'Gel']; ctype.insert(0, 'AGM'); conf = 'Likely, from item number'
    duty = []
    if has(r'HEAVY DUTY|\bHD\b') or hd: duty.append('HD'); cut(r'HEAVY DUTY|\bHD\b')
    if has(r'DEEP CYCLE|\bDC\b|\bDCM\b|\bGC\d+') or i.startswith('IBSRM') or i.startswith('DEKGC'): duty.append('Deep Cycle'); cut(r'DEEP CYCLE')
    if has(r'HYBRID|PRIUS|\bEV\b'): duty.append('Hybrid / EV'); cut(r'HYBRID|PRIUS|\bEV\b')
    use = []
    if has(r'MARINE') or i.startswith('IBSRM'): use.append('Marine'); cut('MARINE')
    if has(r'LAWN|MOWER|L&G') or i.startswith('IBSP'): use.append('Lawn & Garden'); cut(r'LAWN|MOWER|L&G')
    if has(r'TRAILER|TRLR|BREAKAWAY'): use.append('Trailer'); cut(r'TRAILER|TRLR')
    if has(r'\bLIFT\b'): use.append('Lift'); cut(r'\bLIFT\b')
    if has(r'AUXILIARY|\bAUX\b'): use.append('Auxiliary'); cut(r'AUXILIARY|\bAUX\b')
    if has(r'\bATV\b|\bYTX|ETX\d|YTZ|POWERSPORT') or pw or re.search(r'ETX\d|YTZ', i): use.append('Powersport')
    if has(r'KEY FOB|\bFOB\b'): use.append('Key Fob'); cut(r'KEY FOB|\bFOB\b')
    if has(r'WATCH'): use.append('Watch'); cut('WATCH')
    if has(r'BUTTON'): use.append('Button'); cut('BUTTON')
    if has(r'COIN') or re.match(r'^CR\d', cell): use.append('Coin Cell'); cut('COIN( TYPE)?')
    if has(r'1\.55|357') and not use: use.append('Button')
    term = []
    if has(r'DUAL TERM'): term.append('Dual Terminal'); cut(r'DUAL TERM')
    if has(r'THRD POST|THREADED'): term.append('Threaded Post'); cut(r'THRD POST|THREADED')
    elif has(r'TOP POST|AUTO POST|\bPOST\b'): term.append('Top Post'); cut(r'TOP POST|AUTO POST|\bPOST\b')
    if has(r'SCREW|\bSTUD\b'): term.append('Stud Terminal'); cut(r'SCREW|\bSTUD\b')
    if has(r'TOP STUD'): pass
    if has(r'LH\b'): term.append('Left Positive'); cut(r'\+ ?TERM|\bLH\b|\bTOP\b'); left = re.sub(r'\bTOP\b', ' ', left)
    pk = re.search(r'(\d) ?(?:PK|PACK)', d); pack = pk.group(1) + ' pk' if pk else ''
    if pack: cut(r'\d ?(?:PK|PACK)')
    left = re.sub(r'\b(BATTERY|BATTRY|BATTERIES|ENGINE|VEHICLE|SOLD AS EACH|CORE|\d+V|\d+ ?V|THE|AND|OF|NORMAL|\d+\.\d+V|[0-9]+MO|12|24|36|BCI)\b|[;,/\-+]', ' ', left)
    left = ' '.join(w for w in left.split() if w not in ('V', 'A', 'AH'))
    # tidy
    groupnums = grp
    if not grp:
        m = re.search(r'\b(94R|4D|8D|8DLT|H[4-9]|U1R?|GC\d+|140R|\d{2}[A-Z]{0,2}FT\d)\b', d)
        if m: grp = m.group(1)
    old = (x.get('sp') or '')
    if not grp:
        m = re.search(r'Group ([A-Z0-9]+)', old)
        if m: grp = m.group(1)
    # one Battery Type value (md) and one Use value (bu). Terminals, fit notes and brand words are left in the original description.
    if not cell:
        m2 = re.match(r'^(?:ENE|BK[E]?|EVEE?|ENCR|CFL)(CR)?(\d{4})', i)
        if m2 and m2.group(2) in ('2032', '2450', '2016', '2025', '1620', '1632'): cell = 'CR' + m2.group(2)
    if re.match(r'^CR\d{4}$', cell) and 'Lithium' not in ctype: ctype.append('Lithium')
    if re.search(r'DCM$|^GC\d', grp or '') and 'Deep Cycle' not in duty: duty.append('Deep Cycle')
    if 'AGM' in ctype: bt = 'AGM'
    elif 'Gel' in ctype: bt = 'Gel'
    elif 'HD' in duty: bt = 'Heavy Duty'
    elif 'Deep Cycle' in duty: bt = 'Deep Cycle'
    elif 'Sealed Lead Acid' in ctype: bt = 'Sealed Lead Acid'
    elif 'Lithium' in ctype: bt = 'Lithium'
    elif 'Alkaline' in ctype: bt = 'Alkaline'
    elif 'Flooded' in ctype: bt = 'Standard'
    else: bt = ''
    bu = ''
    for u in ('Marine', 'Lawn & Garden', 'Trailer', 'Lift', 'Auxiliary', 'Powersport'):
        if u in use: bu = u; break
    if not bu and 'Hybrid / EV' in duty: bu = 'Hybrid / EV'
    if not bu and any(u in use for u in ('Coin Cell', 'Button', 'Key Fob', 'Watch')): bu = 'Coin Cell'
    sp = []
    if cell: sp.append(cell)
    elif volt and volt != '12': sp.append(volt + ' V')
    seen = [bt] if bt else []
    bu_ = bu
    return ', '.join(sp), ', '.join(seen), conf, bool(ctype or duty), grp, cca, bu_, ah
rows = []; byitem = {x['i']: x for x in I}
ISBATT = lambda x: re.search(r'\bBATT?E?R?(Y|IES)\b|\bAGM\b|\bAMG\b|^ELEC BATTERY', (x.get('d') or '').upper()) is not None
n = {'battery': 0, 'core': 0, 'moved': 0}
for x in I:
    d = (x.get('d') or '').upper()
    if not (ISBATT(x) or x.get('c') == 'Batteries'): continue
    iscore = bool(re.search(r'\bCORE\b', d)) or x['i'].upper().endswith('CORE')
    if re.search(r'HOLD DOWN', d) or re.search(NOT, d) and not re.match(r'^(BATTERY|BATTERIES)[;, ]', d) or (re.match(r'^(BATTERY|BATTERIES)[;, ]*(DISTRIBUTION BLOCK|CHARGER)', d)) or re.search(r'CHARGER|\bFUSE\b|\bBLOCK\b|BLOWER|LATCH|SEALER|REGULATOR|SOLENOID|RELAY|SENSOR|CONTACTOR|CABLE|\bROD\b|\bNUT\b|COVER', d):
        if x.get('c') == 'Batteries':
            old = (x['c'], x.get('pt'))
            x['c'] = 'Additives & Chemicals' if re.search(r'PROTECT|SEALER|CLEANER', d) else 'Electrical'
            rows.append([x['i'], x['d'], old[0], old[1], x['c'], x.get('pt'), '', '', 'Moved out of Batteries', '', ''] ); n['moved'] += 1
        continue
    if not re.match(r'^(BATTERY|BATTERIES|CORE|BATTERY,|ELEC BATTERY)', d) and not re.search(r'CORE;? ?(BATTERY|MOTORCRAFT BATTERY|OPTI BATTERY)|BATTERY; CORE|BATTERY CORE', d) and not x.get('c') == 'Batteries':
        continue
    before = (x['c'], x.get('pt'), x.get('sp'), x.get('md'))
    sp, md, conf, known, bg, cca, bu, ah = parse(x)
    x.pop('bg', None); x.pop('cca', None); x.pop('ca', None); x.pop('bu', None); x.pop('ah', None)
    if ah: x['ah'] = int(float(ah)) if float(ah).is_integer() else float(ah)
    if bu: x['bu'] = bu
    if bg: x['bg'] = bg
    if cca: x['cca'] = int(cca)
    x['pt'] = 'Battery Core' if iscore else 'Battery'
    x['c'] = 'Cores' if iscore else 'Batteries'
    x['sp'] = sp; x['md'] = md
    if iscore:
        b = x['i'][:-4] if x['i'].upper().endswith('CORE') else ''
        if b in byitem: x['cf'] = b; byitem[b]['cr'] = x['i']
    n['core' if iscore else 'battery'] += 1
    rows.append([x['i'], x['d'], before[0], before[1], x['c'], x['pt'], x['sp'], x['md'], conf if known or sp or bg else 'Needs lookup', bg, cca, bu])
for x in I:
    if x.get('cf') and not x.get('sp') and not x.get('md') and not x.get('bg'):
        b = byitem[x['cf']]; x['sp'] = b.get('sp', ''); x['md'] = b.get('md', '')
        for k in ('bg', 'cca', 'bu', 'ah'):
            if b.get(k) and not x.get(k): x[k] = b[k]
        for r in rows:
            if r[0] == x['i']: r[6] = x['sp']; r[7] = x['md']; r[9:12] = [x.get('bg', ''), x.get('cca', ''), x.get('bu', '')]; r[8] = 'From matching battery' if (x['sp'] or x['md'] or x.get('bg')) else r[8]
json.dump(I, open('data/inventory.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(n)
if len(sys.argv) > 1:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook(); ws = wb.active; ws.title = 'Batteries'
    ws.append(['Item #', 'Original description', 'Category before', 'Part before', 'Category now', 'Part now', 'Size / Spec now', 'Battery Type now', 'Source of the details', 'Group', 'CCA', 'Use'])
    for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='2F4B6E')
    rows.sort(key=lambda r: (r[5] or '', r[0]))
    for r in rows: ws.append(r)
    for k, w in enumerate([22, 44, 20, 22, 14, 16, 18, 18, 26, 10, 8, 14], 1): ws.column_dimensions[get_column_letter(k)].width = w
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions; wb.save(sys.argv[1])
