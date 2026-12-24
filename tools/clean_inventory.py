#!/usr/bin/env python3
"""Organizes inventory.json for the Inventory page. Run after tools/build_parts_usage.py: python3 tools/clean_inventory.py
Fields added to every item
  c0  the category Collective Data had (kept as is)
  c   the category used in Fleet Command (worked out from the part)
  pt  part, a clean name such as Motor Oil or Brake Rotor
  sp  size or spec with proper unit case (5W-30, 16 oz, 5 qt, 12 V, 265/60R17)
  tt  tire type (Passenger, Light Truck, Trailer, Commercial or Metric), tires only
  mk  make, one spelling per company
  md  model or variant, with the position (Front, Rear Left) first
The old position field (ps) is gone, it lives in md now.
Items in parts.json (the reviewed catalog) keep its reviewed make. Everything else is parsed from the description and item number."""
import json, re, collections

inv = json.load(open('data/inventory.json'))
cat = {p['pn']: p for p in json.load(open('data/parts.json'))}

# ---------- words ----------
ABBR = {'ASSY': 'ASSEMBLY', 'ASSEM': 'ASSEMBLY', 'HYD': 'HYDRAULIC', 'TRANS': 'TRANSMISSION', 'COND': 'CONDITIONER', 'SUSP': 'SUSPENSION', 'ELEC': 'ELECTRIC',
        'ELECT': 'ELECTRIC', 'PWR': 'POWER', 'TEMP': 'TEMPERATURE', 'PRESS': 'PRESSURE', 'CONV': 'CONVENTIONAL', 'SYN': 'SYNTHETIC', 'ENG': 'ENGINE', 'BRK': 'BRAKE',
        'WINDSHEILD': 'WINDSHIELD', 'SAFTEY': 'SAFETY', 'SEPERATOR': 'SEPARATOR', 'GUAGE': 'GAUGE', 'MINATURE': 'MINIATURE', 'TERRIAN': 'TERRAIN', 'ORING': 'O-RING',
        'BREAKE': 'BRAKE', 'PASSANGER': 'PASSENGER', 'PROGREEIVE': 'PROGRESSIVE', 'UPER': 'UPPER', 'SEP': 'SEPARATOR', 'PADS': 'PAD', 'BRAKES': 'BRAKE', 'ROTORS': 'ROTOR', 'WINSHIELD': 'WINDSHIELD', 'AC': 'A/C', 'QT': 'QUART', 'QTS': 'QUART', 'QUARTS': 'QUART', 'FRT': 'FRONT', 'RR': 'REAR', 'STOKE': 'STROKE', 'COMLETE': 'COMPLETE', 'ASSEMBLE': 'ASSEMBLY'}
ACR = set('OE A/C ABS LED PTO TPMS DEF EGR PCV ECM PCM TCM BCM HVAC GPS USB OEM HD LT ATF SAE CCA VVT MAF MAP TPS EVAP DPF SCR ATV UTV RV SUV PPV CV CVT DOT ISO AW NAPA WIX NGK BG GM GMC PSI LCD AWD RWD FWD 4WD 2WD II III IV VI VII OD ID JD CNH AM FM UV RGB LH RH D/S P/S'.split())
SMALL = {'AND', 'OF', 'FOR', 'WITH', 'TO', 'IN', 'ON', 'THE', 'W/', 'OR', 'A'}
NOPLURAL = {'GAS', 'LENS', 'BUS', 'CROSS', 'GLASS', 'BRASS', 'CHASSIS', 'AXIS', 'PLIERS', 'SPRAY', 'THIS', 'AIRBAG'}
COND = {'NEW', 'REMAN', 'REMANUFACTURED', 'COMPLETE', 'ASSEMBLY', 'KIT', 'SET', 'PREMIUM', 'CORE', 'UNIVERSAL', 'GENERIC', 'FOR', 'AND', 'WITH', 'W/', 'OF', 'THE', 'RED', 'BLUE', 'AMBER',
        'YELLOW', 'WHITE', 'BLACK', 'GREEN', 'CLEAR', 'ORANGE', 'FORD', 'CHEVY', 'CHEVROLET', 'DODGE', 'GMC', 'TOYOTA', 'NISSAN', 'HONDA', 'JEEP', 'RAM', 'KIA', 'HYUNDAI', 'TAHOE', 'IMPALA',
        'SILVERADO', 'F150', 'F250', 'F350', 'F450', 'F550', 'F650', 'E450', 'EXPLORER', 'CAMRY', 'FUSION', 'TRUCK', 'VAN', 'LEFT', 'RIGHT', 'HAND', 'SIDE', 'MISC', 'TYPE', 'SMALL', 'LARGE', 'BIG',
        'STD', 'STANDARD', 'BY', 'BILLED', 'PURPOSE', 'MULTI', 'SINGLE', 'DUAL', 'BULK', 'DRUM', 'PAIL', 'QUART', 'GALLON', 'HEAVY', 'DUTY', 'LIGHT', 'OLD', 'USED'}
HEADDENY = {'STARTER': {'ENGINE', 'MOTOR'}, 'ALTERNATOR': {'ENGINE', 'GENERATOR', 'TRACTOR'}, 'RADIATOR': {'COOLING', 'ENGINE', 'HEATING'}, 'THERMOSTAT': {'COOLANT', 'COOLING', 'ENGINE', 'HOUSING'},
            'FAN': {'ENGINE', 'COOLING'}, 'COMPRESSOR': {'UNIT'}, 'PUMP': set(), 'CORE': set()}

def sing(w):
    if w in NOPLURAL or len(w) < 4: return w
    if w.endswith('IES'): return w[:-3] + 'Y'
    if re.search(r'(CHES|SHES|XES|SSES)$', w): return w[:-2]
    if w.endswith('S') and not re.search(r'(SS|US|IS)$', w): return w[:-1]
    return w

def tcase(s):
    out = []
    for i, w in enumerate(s.split()):
        u = w.upper()
        if u in ACR: out.append(u)
        elif i and u in SMALL: out.append(w.lower())
        elif re.search(r'\d', w) and re.fullmatch(r'[A-Z0-9/.\-"]+', u) and not re.fullmatch(r'\d+(?:\.\d+)?', u) and not re.search(r'[a-z]', w) and re.search(r'[A-Z]', u): out.append(u)
        elif '-' in w and not re.search(r'\d', w): out.append('-'.join(p.capitalize() if p.upper() not in ACR else p.upper() for p in w.split('-')))
        elif '/' in w and len(w) <= 5: out.append(u)
        else: out.append(w.capitalize())
    return ' '.join(out)

# ---------- makes, one spelling per company ----------
MAKEMAP = {'bgproducts': 'BG', 'bg': 'BG', 'acdelco': 'ACDelco', 'generalmotors': 'General Motors', 'gm': 'General Motors', 'interstatebatteries': 'Interstate', 'interstate': 'Interstate',
           'mobile1': 'Mobil 1', 'mobil1': 'Mobil 1', 'wd40': 'WD-40', 'casenewholland': 'Case New Holland', 'cnh': 'Case New Holland', 'strobesrus': 'Strobes-R-Us', 'napa': 'NAPA', 'wix': 'WIX',
           'ngk': 'NGK', 'cgr': 'CGR', 'lucasoil': 'Lucas Oil', 'lucas': 'Lucas Oil', 'rotella': 'Shell Rotella', 'shellrotella': 'Shell Rotella', 'petrocanada': 'Petro-Canada', 'mercedes': 'Mercedes-Benz',
           'mercedesbenz': 'Mercedes-Benz', 'misc': '', 'acd': 'ACDelco', 'aci': 'ACI', 'ejward': 'EJ Ward', 'truckLite'.lower(): 'Truck-Lite', 'felpro': 'Fel-Pro', 'purplepower': 'Purple Power',
           'firstvehicle': 'First Vehicle', 'johndeere': 'John Deere', 'jd': 'John Deere', 'amazon': 'Amazon', 'carquest': 'Carquest', 'motorcraft': 'Motorcraft', 'valvoline': 'Valvoline',
           'castrol': 'Castrol', 'bobcat': 'Bobcat', 'toro': 'Toro', 'cummins': 'Cummins', 'goodyear': 'Goodyear', 'michelin': 'Michelin', 'bridgestone': 'Bridgestone', 'firestone': 'Firestone',
           'continental': 'Continental', 'balkamp': 'Balkamp', 'baldwin': 'Baldwin', 'dorman': 'Dorman', 'gates': 'Gates', 'mopar': 'Mopar', 'whelen': 'Whelen', 'robinair': 'Robinair'}
def mkey(s): return re.sub(r'[^a-z0-9]', '', (s or '').lower())
allmk = collections.Counter()
for x in inv:
    if x.get('m'): allmk[x['m']] += 1
for p in cat.values():
    if p.get('br'): allmk[p['br']] += 1
spell = {}
for k in {mkey(m) for m in allmk}:
    c = [(n, m) for m, n in allmk.items() if mkey(m) == k]
    spell[k] = max(c)[1]
def canon(m):
    if not m: return ''
    k = mkey(m)
    if k in MAKEMAP: return MAKEMAP[k]
    return spell.get(k, m)

def alpha(pn):
    m = re.match(r'[A-Za-z]+', pn)
    return m.group(0).upper() if m else ''
votes = collections.defaultdict(collections.Counter)
for pn, p in cat.items():
    if p.get('br') and alpha(pn): votes[alpha(pn)][canon(p['br'])] += 1
for x in inv:
    if x.get('m') and alpha(x['i']): votes[alpha(x['i'])][canon(x['m'])] += 1
pref = {k: c.most_common(1)[0][0] for k, c in votes.items() if len(k) >= 2}
# tire makers seen in item numbers and not in the data above. Guesses until confirmed.
for k, v in (('BFG', 'BFGoodrich'), ('BST', 'Bridgestone'), ('MIC', 'Michelin')): pref.setdefault(k, v)
KNOWN = sorted({canon(m) for m in allmk} | set(v for v in MAKEMAP.values() if v) | set(pref.values()), key=lambda s: -len(s))
KNOWN = [k for k in KNOWN if len(k) >= 2 and k not in ('Generic',)]
BRANDRX = [(re.compile(r'(?<![A-Z0-9])' + re.escape(k.upper()).replace(r'\ ', r'[ \-]?').replace(r'\-', r'[ \-]?') + r'(?![A-Z0-9])'), k) for k in KNOWN]
for alias, c in (('AC DELCO', 'ACDelco'), ('BG PRODUCTS', 'BG'), ('GENERAL MOTORS', 'General Motors'), ('LUCAS', 'Lucas Oil'), ('ROTELLA', 'Shell Rotella'), ('MOBILE 1', 'Mobil 1'), ('WD40', 'WD-40'), ('MOBIL', 'Mobil 1')):
    BRANDRX.insert(0, (re.compile(r'(?<![A-Z0-9])' + alias + r'(?![A-Z0-9])'), c))

def make_of(x):
    if x.get('m'): return canon(x['m'])
    a = alpha(x['i'])
    for n in range(len(a), 1, -1):
        if a[:n] in pref: return pref[a[:n]]
    return ''

# ---------- specs ----------
NUM = r'(\d+(?:\.\d+)?(?:[- ]\d+/\d+)?|\d+/\d+)'
UNITS = [('FL ?OZ|OZ|OUNCES?', 'oz'), ('QUARTS?|QTS?|QT', 'qt'), ('GALLONS?|GALS?|GAL', 'gal'), ('LITERS?|LITRES?|LTR', 'L'), ('ML', 'mL'), ('POUNDS?|LBS?', 'lb'), ('KG', 'kg'),
         ('INCHES|INCH|IN', 'in'), ('FEET|FOOT|FT', 'ft'), ('MM', 'mm'), ('CM', 'cm'), ('PSI', 'psi'), ('VOLTS?', 'V'), ('AMPS?|AMPERES?', 'A'), ('WATTS?', 'W'), ('PLY', 'ply'), ('PK|PACK', 'pk'), ('CCA', 'CCA'), ('HP', 'hp')]
UNITRX = [(re.compile(r'(?<![A-Z0-9./])' + NUM + r'\s?-?(?:' + u + r')(?![A-Z0-9])'), o) for u, o in UNITS]
ATT = [(re.compile(r'(?<![A-Z0-9./])(\d+(?:\.\d+)?)(V|A|W|L|M)(?![A-Z0-9])'), {'V': 'V', 'A': 'A', 'W': 'W', 'L': 'L', 'M': 'm'})]
SIZES_TIRE = [r'\d{3}/\d{2}/\d{2}(?:\.\d)?', r'\d{5}R\d{2}(?:\.\d)?', r'\d{2,3}/\d{2}Z?R-?\d{2}(?:\.\d)?', r'\d{2}(?:\.\d)?R-?\d{2}(?:\.\d)?', r'\d{1,3}(?:\.\d+)?\s?[X]\s?\d{1,4}(?:\.\d+)?(?:\s?[X]\s?\d{1,3}(?:\.\d+)?)?']
TIRE_PRI = [re.compile(r'(?<![A-Z0-9])((?:P|LT|ST)?' + p + r'(?:LT|C)?)(?![A-Z0-9])') for p in SIZES_TIRE]
VISC = re.compile(r'(?<![A-Z0-9])(\d{1,2}|O)\s?W\s?-?\s?(\d{2,3})(?![A-Z0-9])')
SAE = re.compile(r'(?<![A-Z0-9])SAE\s?(\d{2,3})W?(?![A-Z0-9])')
WEIGHT = re.compile(r'(?<![A-Z0-9])(\d{2})\s?WEIGHT(?![A-Z0-9])')
AWG = re.compile(r'(?<![A-Z0-9])AW-?(\d{2,3})(?![A-Z0-9])')
GROUP = re.compile(r'(?<![A-Z0-9])(?:GROUP|GRP)\s?([0-9]{1,3}[A-Z]{0,2}|U1|H\d+)(?![A-Z0-9])')
THREAD = re.compile(r'(?<![A-Z0-9])(M\d{1,2}(?:\.\d+)?)\s?X\s?(\d+(?:\.\d+)?)(?:\s?X\s?(\d+(?:\.\d+)?))?(?![A-Z0-9])')

def clean_num(n):
    n = n.strip()
    return re.sub(r'^0+(\d)', r'\1', n)

def extract_specs(u, tire):
    specs = []
    def take(rx, fmt):
        nonlocal u
        while True:
            m = rx.search(u)
            if not m: break
            s = fmt(m)
            if s and s not in specs: specs.append(s)
            u = u[:m.start()] + ' ' + u[m.end():]
    if tire:
        for rx in TIRE_PRI:
            m = rx.search(u)
            if m:
                s = re.sub(r'\s', '', m.group(1))
                s = re.sub(r'^(P|LT|ST)?(\d{3})/(\d{2})/(\d{2}(?:\.\d)?)', r'\1\2/\3R\4', s)
                s = re.sub(r'^(P|LT|ST)?(\d{3})(\d{2})R', r'\1\2/\3R', s)
                s = re.sub(r'^(\d{2})R(\d{2})5$', r'\1R\2.5', s).replace('X', 'x'); specs.append(s); u = u[:m.start()] + ' ' + u[m.end():]; break
    take(VISC, lambda m: '%sW-%s' % (m.group(1).replace('O', '0'), m.group(2)))
    take(SAE, lambda m: 'SAE ' + m.group(1))
    take(WEIGHT, lambda m: 'SAE ' + m.group(1))
    take(AWG, lambda m: 'AW ' + m.group(1))
    take(GROUP, lambda m: 'Group ' + m.group(1))
    take(THREAD, lambda m: 'x'.join([m.group(1).upper()] + [clean_num(g) for g in m.groups()[1:] if g]))
    for rx, o in UNITRX:
        take(rx, lambda m, o=o: clean_num(re.sub(r'\s+', ' ', m.group(1)).replace(' ', '-' if '/' in m.group(1) and ' ' in m.group(1) else ' ')) + ' ' + o)
    for rx, mp in ATT: take(rx, lambda m, mp=mp: clean_num(m.group(1)) + ' ' + mp[m.group(2)])
    return specs, u

# ---------- positions ----------
POSMAP = {'FRONT': 'Front', 'FR': 'Front', 'REAR': 'Rear', 'LEFT': 'Left', 'LH': 'Left', 'RIGHT': 'Right', 'RH': 'Right', 'DRIVER': 'Driver Side', 'DRIVERS': 'Driver Side', 'D/S': 'Driver Side',
          'D/SIDE': 'Driver Side', 'DS': 'Driver Side', 'PASSENGER': 'Passenger Side', 'PASS': 'Passenger Side', 'UPPER': 'Upper', 'LOWER': 'Lower', 'INNER': 'Inner', 'OUTER': 'Outer',
          'L/FRONT': 'Front Left', 'R/FRONT': 'Front Right', 'L/REAR': 'Rear Left', 'R/REAR': 'Rear Right', 'FT': 'Front'}
POSGRP = {'Front': 0, 'Rear': 0, 'Front Left': 0, 'Front Right': 0, 'Rear Left': 0, 'Rear Right': 0, 'Left': 1, 'Right': 1, 'Driver Side': 1, 'Passenger Side': 1, 'Upper': 2, 'Lower': 2, 'Inner': 2, 'Outer': 2}

# ---------- type words, learned from the data ----------
def split_head(text):
    s = re.sub(r'\s+', ' ', text.replace('\r', '\n').split('\n')[0].replace('"', ' ')).strip()
    p = re.split(r'\s*[;,:]\s*', s, maxsplit=1)
    return p[0], (p[1] if len(p) > 1 else '')

def toks_of(s):
    s = s.upper().replace(',', ' ').replace(';', ' ')
    s = re.sub(r'\bO[ \-]?RING\b', 'O-RING', s)
    s = re.sub(r'\bA/?C\b', 'A/C', s)
    s = re.sub(r'\bL(?:EFT)?\s?HAND\b', 'LEFT', s); s = re.sub(r'\bR(?:IGHT)?\s?HAND\b', 'RIGHT', s)
    s = re.sub(r'\b(DRIVER|PASSENGER)\s?SIDE\b', r'\1', s)
    out = []
    for t in s.split():
        t = t.strip('.-')
        if not t: continue
        out.append(ABBR.get(t, t))
    return out

def learn_typewords():
    cnt = collections.Counter()
    for x in inv:
        d = x.get('d')
        if not d: continue
        h, r = split_head(d)
        if not r: continue
        t = [w for w in toks_of(r) if w not in POSMAP and not re.search(r'\d', w)]
        if t and t[0] not in COND: cnt[t[0]] += 1
        if len(t) > 1 and t[0] not in COND and t[1] not in COND: cnt[t[1]] += 0.5
    return {w for w, n in cnt.items() if n >= 4 and len(w) > 1 and w.isalpha() or w in ('A/C', 'O-RING')} - {w for w in COND}
TYPEW = learn_typewords()
TYPEW |= {'A/C', 'O-RING', 'V-BELT', 'MASS', 'AIR', 'FLOW', 'OIL', 'FUEL', 'CABIN', 'BRAKE', 'WIPER', 'WINDOW', 'WASHER', 'HYDRAULIC', 'TRANSMISSION', 'POWER', 'STEERING', 'COOLANT', 'WATER', 'HEATER',
          'SPARK', 'GLOW', 'IGNITION', 'VALVE', 'COVER', 'INTAKE', 'EXHAUST', 'MANIFOLD', 'PAN', 'SERPENTINE', 'TIMING', 'CHAIN', 'SWAY', 'BAR', 'TIE', 'ROD', 'BALL', 'JOINT', 'CONTROL', 'TURN', 'SIGNAL',
          'MARKER', 'STROBE', 'BATTERY', 'WHEEL', 'LUG', 'HUB', 'FUEL', 'TANK', 'DOOR', 'HOOD', 'TAILGATE', 'MIRROR', 'BLOWER', 'EXPANSION', 'PURGE', 'OXYGEN', 'PRESSURE', 'TEMPERATURE', 'CRANKSHAFT',
          'CAMSHAFT', 'THROTTLE', 'POSITION', 'SPEED', 'KNOCK', 'ABS', 'TPMS', 'PCV', 'EGR', 'DEF', 'DIESEL', 'GREASE', 'SPRAY', 'BRASS', 'DRAIN', 'FLANGE', 'HEX', 'CAP', 'LOCK', 'CABLE', 'POSITIVE', 'NEGATIVE'}
TYPEW -= {'LEFT', 'RIGHT', 'FRONT', 'REAR', 'UPPER', 'LOWER', 'INNER', 'OUTER'} | COND
TYPEW -= set('ALL AT ON TO IN UP DOWN EA GA GAL OZ LB SAME SUN HEATHER DURANGO WRANGLER ASSURANCE EAGLE RSA TR GY JD LF RF RT HH HHF HI HT LONG SHORT FLAT SQUARE ROUND STRAIGHT CURVED GOLD GRAY TOP BACK BASE DOUBLE SUPER MAX SERIES SYSTEM SERVICE REPAIR REBUILD REBUILT REPLACEMENT GROUP GRP JOHN GM AMP PSI VOLT INCH SAE PADS ROTORS BRAKES NAPA WIX CUMMINS KUBOTA TORO GOODYEAR BALDWIN MOTORCRAFT INTERSTATE ENDURANCE FLEETRUNNER WORKHORSE SNAPPER PERMATEX BANDIT PROX CARB DASH HEATED MUD LATEX LAWN'.split())
BRANDWORDS = {w for k in KNOWN for w in re.split(r'[^A-Z0-9]+', k.upper()) if len(w) > 2}
TYPEW -= BRANDWORDS - {'AIR', 'FUEL', 'OIL', 'BRAKE'}

# ---------- aliases, the same part written in different orders ----------
ALIAS = {frozenset(k.split()): v for k, v in {
    'MASTER BRAKE CYLINDER': 'Brake Master Cylinder', 'BAR SWAY LINK': 'Sway Bar Link', 'SWAY BAR LINK': 'Sway Bar Link', 'SEAL INJECTOR KIT': 'Injector Seal Kit', 'COVER VALVE GASKET': 'Valve Cover Gasket',
    'COVER VALVE ENGINE': 'Valve Cover', 'MOTOR ENGINE MOUNT': 'Engine Mount', 'MOUNT MOTOR': 'Engine Mount', 'SENSOR AIR FLOW MASS': 'Mass Air Flow Sensor', 'SENSOR AIR MAS': 'Mass Air Flow Sensor',
    'SENSOR PRESSURE TIRE': 'Tire Pressure Sensor', 'SENSOR TPMS': 'TPMS Sensor', 'HOSE RADIATOR UPPER': 'Radiator Hose', 'PUMP WATER ENGINE': 'Water Pump', 'ARM CONTROL SUSPENSION': 'Control Arm',
    'FILTER AIR CABIN': 'Cabin Air Filter', 'FILTER CABIN': 'Cabin Air Filter', 'SWITCH WINDOW POWER': 'Power Window Switch', 'SWITCH MASTER WINDOW': 'Master Window Switch', 'PAD BRAKE': 'Brake Pad',
    'PAD BRAKE DISC': 'Brake Pad', 'BRAKE DISC PAD': 'Brake Pad', 'ROTOR BRAKE': 'Brake Rotor', 'ROTOR DISC': 'Brake Rotor', 'CALIPER BRAKE': 'Brake Caliper'}.items()}

# ---------- categories ----------
CATRULES = [
    (r'\bfilter\b', 'Filters'), (r'^tire\b|\btire$|^wheel\b|\blug nut\b|\bwheel (?:nut|stud|weight)|\bvalve stem\b|\brim\b|\btpms\b|\btire\b', 'Tires & Wheels'), (r'\bwiper\b', 'Wipers'),
    (r'\bbattery cable\b|\bbattery (?:terminal|tray|hold|clamp|box)', 'Electrical'), (r'\bbattery core\b|\bcore\b', 'Cores'), (r'^battery\b|\bbattery$', 'Batteries'),
    (r'\bmotor oil$|\bgear oil$|^oil$|\boil$|\bfluid$|\bcoolant$|\bantifreeze|^grease$|\bgrease$|\blubricant$|^def$|\btransmission fluid', 'Fluids & Lubricants'),
    (r'\brtv\b|\bgasket maker|\bglue\b|\bgel\b|\bcleaner|\badditive|\bsealant|\badhesive|\btreatment|\bdegreaser|\bpenetrant|\bthread ?locker|\bsilicone|\bpaint|\bpolish|\bwax\b|\bsoap|\bdetergent|\bsolvent|\bstabilizer$', 'Additives & Chemicals'),
    (r'\bbrake\b|\bcaliper|\brotor\b|\bdrum\b|\bshoe\b|\bslack adjuster|\bwheel cylinder|\bmaster cylinder|\babs\b', 'Brakes'),
    (r'\bspark plug|\bignition coil|\bglow plug|\bignition\b|\bcoil\b', 'Ignition'),
    (r'\bstrut|\bshock|\bcontrol arm|\btie rod|\bball joint|\bsway bar|\bsteering|\bidler arm|\bpitman|\bdrag link|\bknuckle|\bleaf spring|\bcoil spring|\bspring\b|\bkingpin|\btrack bar', 'Steering & Suspension'),
    (r'\baxle|\bcv\b|\bu-joint|\bdriveshaft|\bdrive shaft|\bclutch|\bdifferential|\btransfer case|\bflywheel|\bpto\b|\btransmission\b|\bflex ?plate', 'Drivetrain'),
    (r'\bradiator|\bthermostat|\bwater pump|\bheater hose|\bcoolant|\bfan\b|\boverflow|\bcooling|\bheater core', 'Cooling System'),
    (r'\ba/c\b|\bcompressor|\bcondenser|\bevaporator|\bblower|\bexpansion valve|\baccumulator|\bcabin|\brefrigerant', 'A/C & Heating'),
    (r'\bfuel (?:pump|injector|line|cap|tank|rail|pressure|sender)|\binjector|\bthrottle body|\bcarburetor|\bfuel\b', 'Fuel System'),
    (r'\balternator|\bstarter\b|\brelay|\bfuse|\bswitch|\bsolenoid|\bharness|\bconnector|\bmodule|\bwiring|\bterminal|\bsensor|\bwire\b|\bcircuit|\bhorn\b|\bmotor\b|\bregulator|\bgauge|\bcable\b', 'Electrical'),
    (r'\blight\b|\blamp|\bbulb|\blens\b|\bstrobe|\bheadlight|\btaillight|\bmarker', 'Lighting'),
    (r'\bbolt\b|\bnut\b|\bscrew|\bwasher|\bpin\b|\bclip\b|\brivet|\bstud\b|\bcotter|\bfastener|\bretainer|\bgrommet|\bclamp|\bbracket', 'Hardware & Fasteners'),
    (r'\bfitting|\bcoupl|\bgladhand|\bair line|\bhydraulic (?:hose|cylinder|pump)|\bair brake|\bair dryer|\bhose\b|\bcylinder\b|\bpump\b|\bvalve\b|\btube\b', 'Hydraulics & Air'),
    (r'\bgasket|\bseal\b|\bo-ring|\bpiston|\btiming|\bcamshaft|\bcrankshaft|\bcylinder head|\bmanifold|\bturbo|\boil pan|\boil pump|\bengine|\bbelt|\bpulley|\btensioner|\bbearing|\bbushing|\bmount\b|\bcap\b|\bplug\b', 'Engine'),
    (r'\bdoor|\bhood|\blatch|\bhandle|\bmirror|\bglass|\bwindow|\bbumper|\bfender|\bpanel|\btrim|\bseat|\bhinge|\bcover\b|\bbody\b|\bweatherstrip|\bbracket|\bblade|\bbrush', 'Body & Hardware'),
    (r'\btowel|\brag\b|\btape\b|\btie\b|\bglove|\blabel|\btarp|\bbroom|\bbag\b|\bcan\b|\bbucket|\bfunnel|\bsign\b|\bkit\b', 'Shop Supplies & Misc')]
CATRX = [(re.compile(p), c) for p, c in CATRULES]
C0MAP = {'Braking': 'Brakes', 'Electrical': 'Electrical', 'Engine': 'Engine', 'Lighting': 'Lighting', 'A/C & Heating': 'A/C & Heating', 'Steering': 'Steering & Suspension', 'Suspension': 'Steering & Suspension',
         'Cab Exterior': 'Body & Hardware', 'Exterior': 'Body & Hardware', 'Cab Interior': 'Body & Hardware', 'Chemicals': 'Additives & Chemicals', 'Filter': 'Filters', 'Filtration': 'Filters',
         'Air Filter': 'Filters', 'Fuel Filter': 'Filters', 'Oil Filter': 'Filters', 'Tires': 'Tires & Wheels', 'Fire': 'Fire', 'Fire Special': 'Fire', 'Shop Supplies': 'Shop Supplies & Misc',
         'General': 'Shop Supplies & Misc', 'Motor Oil': 'Fluids & Lubricants', 'Oil': 'Fluids & Lubricants', 'Fuel': 'Fluids & Lubricants', 'Batteries': 'Batteries', 'Blades': 'Wipers',
         'Used Parts': 'Cores', 'HD Special': 'Other', 'Other': 'Other', 'Canceiver': 'Electrical'}
def categorize(part, c0, mk, md=''):
    if c0 in ('Fire', 'Fire Special'): return 'Fire'
    for text in (part.lower(), (part + ' ' + md).lower()):
        for rx, c in CATRX:
            if rx.search(text): return c
    return C0MAP.get(c0, 'Other')

# ---------- the parser ----------
OVR = {'BG115': ('Engine Oil Treatment', '', 'Advance Formula'), 'OCB10406': ('Octane Booster', '', '104 Octane'),
       'PTFREIGHT': ('Freight', '', 'Pass-Through SCM'), 'SERVICEPARTS': ('Service Parts', '', 'For Service Work'),
       'MISCFTLPARTS': ('Miscellaneous Parts', '', 'FTL'), 'PEBREFILL': ('Bin Refill', '', 'Pre-Expended'),
       'NES32LB': ('Propane Refill', '33 lb', ''), 'BGKF65N1TD': ('Fuel System Cleaner', '', 'Platinum'),
       'COC1234YF': ('Refrigerant', 'R-1234yf', ''), 'NCBBD022': ('PAG Oil', 'PAG 46', 'With Dye'),
       'NCBBLA018': ('Refrigerant Dye', '', 'R-1234yf'),
       'KBK597534360': ('Mower Blade', '20-1/2 in x 1.325 in', 'Rotary', 'Kubota ZD1211L')}
TYPOS = [(r'\bBOSH\b', 'BOSCH'), (r'\bGALLO\b', 'GALLON'), (r'\bREPLACEMNT\b', 'REPLACEMENT'), (r'\bEGINE\b', 'ENGINE'),
         (r'\bREFIL\b', 'REFILL'), (r'\bSTOKE\b', 'STROKE'), (r'\bASSURAN\b', 'ASSURANCE'), (r'\bEAG\b', 'EAGLE'),
         (r'\bSPY\b', 'SPRAY'), (r'\bSPARY\b', 'SPRAY'), (r'\bSTRIPP\b', 'STRIPPER'), (r'\bUPER\b', 'UPPER'), (r'\b(\d+)INC\b', r'\1IN')]

def fixdesc(d):
    for a, b in TYPOS: d = re.sub(a, b, d, flags=re.I)
    if re.match(r'^\s*(P|LT|ST)?\d{3}[/ ]?\d{2}\s?Z?R-?\d{2}', d, re.I) and not re.match(r'(?i)tire', d): d = 'TIRE; ' + d
    if re.match(r'(?i)tire', d):
        d = re.sub(r'(?i)\b(GY|FIR|CONT|CNT)\b', ' ', d)
        d = re.sub(r'\b(\d{3})\s(\d{2}Z?R)', r'\1/\2', d)
        d = re.sub(r'\bR-(\d{2})', r'R\1', d)
        d = re.sub(r'(R\d{2}(?:\.\d)?)([A-Z]{2,})', r'\1 \2', d)
        d = re.sub(r'\b(\d{3})(\d{2})R(\d{2})\b', r'\1/\2R\3', d)
    d = re.sub(r'(?i)^bulk;\s*(.*\d\s?W)', r'OIL; \1', d)
    d = re.sub(r'(?i)\bBY\s+(THE\s?)?(QUART|QT)S?\b', ' ', d)
    d = re.sub(r'(?i)^wiper;\s*(?!arm|motor|blade|switch|washer|linkage|pump)', 'WIPER BLADE; ', d)
    d = re.sub(r'(?i)^spin;\s*on lube', 'FILTER; LUBE SPIN-ON', d)
    d = re.sub(r'(?i)^filter;\s*oil lube', 'FILTER; OIL', d)
    d = re.sub(r'(?i)\bpass through\b', 'PASS-THROUGH', d)
    d = re.sub(r'(?i)^fluid;\s*(power steering|brake|washer|windshield washer|differential)\b', r'\1 FLUID;', d)
    d = re.sub(r'(?i)[\s,]+(QT|QTS|QUART|QUARTS)\s*$', '', d)
    return d

def parse(x):
    d = fixdesc((x.get('d') or '').strip())
    cat0 = x.get('c0') or x['c']
    if not d:
        t = x['i'].strip()
        if re.match(r'\d', t) and cat0 in ('Motor Oil', 'Oil'): d = cat0 + '; ' + t
        elif ' ' in t and re.fullmatch(r'[A-Za-z0-9 ]+', t): d = re.sub(r'\d+$', '', t).strip()
        else: d = cat0
    head, rest = split_head(d)
    hu = head.upper()
    leadpos = ''
    if hu in POSMAP and rest: leadpos = POSMAP[hu]; head, rest = rest, ''; hu = head.upper()
    tire = hu.startswith('TIRE') or cat0 == 'Tires' and 'TIRE' in hu
    specs, rest2 = extract_specs(rest.upper(), tire or hu in ('WHEEL', 'TUBE', 'RIM'))
    hspecs, head2 = extract_specs(hu, tire) if not rest else ([], hu)
    specs += [s for s in hspecs if s not in specs]
    mk = make_of(x)
    fit = ''
    m = re.search(r'\bFOR\b(.*)$', head2 if not rest else rest2)
    if m:
        fit = m.group(1).strip()
        if rest: rest2 = rest2[:m.start()]
        else: head2 = head2[:m.start()]
    found = ''
    for rx, name in BRANDRX:
        for src in ('rest', 'head'):
            s = rest2 if src == 'rest' else head2
            mm = rx.search(s)
            if mm:
                if not mk: mk = name; found = name
                if name == mk:
                    if src == 'rest': rest2 = rest2[:mm.start()] + ' ' + rest2[mm.end():]
                    else: head2 = head2[:mm.start()] + ' ' + head2[mm.end():]
    itoks = [t for t in re.split(r'[^A-Z0-9]+', x['i'].upper()) if len(t) >= 4]
    def drop_item(ts): return [t for t in ts if not (re.search(r'\d', t) and any(t == it or (len(t) >= 4 and t in it) for it in itoks))]
    rt = drop_item(toks_of(rest2)); ht = toks_of(head2)
    pos = [leadpos] if leadpos else []
    def pull_pos(ts):
        out = []; i = 0
        while i < len(ts):
            t = ts[i]
            if t in POSMAP and not (t == 'FT' and False):
                p = POSMAP[t]
                if p not in pos: pos.append(p)
                if t in ('DRIVER', 'PASSENGER', 'LEFT', 'RIGHT') and i + 1 < len(ts) and ts[i + 1] in ('SIDE', 'HAND'): i += 1
            elif t in ('SIDE', 'HAND') and out and out[-1] in ('DRIVER', 'PASSENGER'): pass
            else: out.append(t)
            i += 1
        return out
    # no separator, so the noun is the last word and what comes before it may be type words
    ht = pull_pos(ht)
    if rest or len(ht) <= 1:
        noun = ht[-1] if ht else ''
        pre = ht[:-1]
        rt = pull_pos(rt)
    else:
        noun = ht[-1]; pre = ht[:-1]; rt = pull_pos(rt)
    pre = pull_pos(pre)
    noun = sing(noun) if noun else ''
    deny = HEADDENY.get(noun, set())
    typ = []
    oilw = None
    if noun in ('OIL', 'FLUID'):
        allw = set(rt + pre)
        specw = ' '.join(specs)
        if noun == 'OIL':
            if 'GEAR' in allw: oilw = ['GEAR', 'OIL']; drop = {'GEAR', 'OIL'}
            elif 'HYDRAULIC' in allw or 'AW ' in specw: oilw = ['HYDRAULIC', 'FLUID']; drop = {'HYDRAULIC'}
            elif allw & {'DEXRON', 'ATF', 'MERCON', 'TRANSMISSION'}: oilw = ['TRANSMISSION', 'FLUID']; drop = {'TRANSMISSION', 'ATF'}
            elif 'VACUUM' in allw: oilw = ['VACUUM', 'PUMP', 'OIL']; drop = {'VACUUM', 'PUMP'}
            elif 'CHAIN' in allw: oilw = ['BAR', 'AND', 'CHAIN', 'OIL']; drop = {'BAR', 'CHAIN', 'AND'}
            elif 'CYCLE' in allw or '2' in allw: oilw = ['2-CYCLE', 'OIL']; drop = {'CYCLE', '2', '2-CYCLE', 'MIX'}
            elif re.search(r'W-|SAE', specw) or allw & {'ENGINE', 'MOTOR', 'SYNTHETIC', 'CONVENTIONAL', 'DIESEL', 'DEXOS', 'FULL', 'MOTORCYCLE'}: oilw = ['MOTOR', 'OIL']; drop = {'ENGINE', 'MOTOR', 'OIL'}
        if oilw:
            rt = [w for w in rt if w not in drop]; pre = [w for w in pre if w not in drop]
    if rest or True:
        lim = 2 if noun in ('SEALANT', 'CLEANER', 'ADHESIVE', 'GREASE', 'LUBRICANT', 'ADDITIVE', 'TREATMENT') else 3
    rt = [w for w in rt if w != noun and w not in deny]
    held = []
    while not oilw and rt and len(typ) < lim:
        w = rt[0]
        if re.search(r'\d', w) or w in ('RED', 'BLUE', 'AMBER', 'YELLOW', 'WHITE', 'BLACK', 'GREEN', 'CLEAR', 'ORANGE', 'GRAY'): held.append(rt.pop(0)); continue
        if w in TYPEW and not (w in ('ENGINE', 'COOLING', 'AUX') and typ) and w not in typ: typ.append(rt.pop(0)); continue
        break
    rt = held + rt
    pre_typ = []
    while not oilw and pre and pre[-1] in TYPEW and len(pre_typ) < 3: pre_typ.insert(0, pre.pop())
    words = oilw or (pre_typ + typ + [noun])
    extra = [w for w in pre + rt if w != noun and w not in ('BY', 'THE', 'THEQUART', 'BILLED')]
    key = frozenset(words)
    part = ALIAS.get(key) or tcase(' '.join(words))
    if re.fullmatch(r'(?i)generic\d*|unit specific\d*|universal\d*', part) or not words[-1]:
        part = tcase(cat0 if cat0 not in ('Other',) else 'Item')
    pos.sort(key=lambda p: (POSGRP.get(p, 3)))
    mdparts = []
    if pos: mdparts.append(' '.join(pos))
    ex = tcase(' '.join(extra + (re.sub(r'\s+', ' ', fit).split() if fit else []))) if (extra or fit) else ''
    if fit: ex = (tcase(' '.join(extra)) + ' ' if extra else '') + 'For ' + tcase(fit) if False else ex
    if ex: mdparts.append(ex)
    return {'pt': part, 'sp': ', '.join(specs), 'mk': mk, 'md': ', '.join(mdparts), 'tire': tire, 'fu': tcase(fit) if fit else ''}

TT = {'P': 'Passenger', 'LT': 'Light Truck', 'ST': 'Trailer', 'C': 'Commercial'}
def tire_type(s):
    m = re.match(r'^(P|LT|ST)(\d{2,3}/\d{2}.*)$', s)
    if m: return TT[m.group(1)], m.group(2)
    m = re.match(r'^(\d{2,3}/\d{2}Z?R-?\d{2}(?:\.\d)?)(C|LT)$', s)
    if m: return TT[m.group(2)], m.group(1)
    if re.match(r'^\d{2,3}/\d{2}Z?R-?\d{2}', s): return 'Metric', s
    return '', s

n_cat = 0
for x in inv:
    for k in ('pt', 'sp', 'mk', 'md', 'ps', 'tt'): x.pop(k, None)
    x['c0'] = x.get('c0') or x['c']
    r = parse(x)
    p = cat.get(x['i'])
    if p:
        n_cat += 1
        if p.get('br'): r['mk'] = canon(p['br'])
    r['mk'] = canon(r['mk'])
    if x['i'] in OVR: o = OVR[x['i']]; r['pt'], r['sp'], r['md'] = o[:3]; r['fu'] = o[3] if len(o) > 3 else r.get('fu', '')
    if r['pt'] in ('Antifreeze', 'Coolant') and re.match(r'^\d+/\d+\b', r['md']):
        m = re.match(r'^(\d+/\d+)\s*(.*)$', r['md']); r['sp'] = m.group(1); r['md'] = m.group(2)
    tt, sp = tire_type(r['sp'])
    x['pt'] = r['pt']; x['sp'] = sp; x['mk'] = r['mk']; x['md'] = r['md']
    if r.get('fu'): x['fu'] = r['fu']
    else: x.pop('fu', None)
    if tt and (r['tire'] or x['c0'] == 'Tires'): x['tt'] = tt
    elif tt: x['sp'] = r['sp']
    x['c'] = categorize(x['pt'], x['c0'], x['mk'], x['md'])
    if x['pt'] == 'Tire' or x['c0'] == 'Tires' and x['pt'] in ('Tire', 'Tires'): x['c'] = 'Tires & Wheels'

# the same item number twice: keep the row with a description
seen = {}
for x in inv:
    if x.get('d') or x['i'] not in seen: seen.setdefault(x['i'], x)
inv = [x for x in inv if x.get('d') or seen.get(x['i']) is x or not any(y is not x and y['i'] == x['i'] and y.get('d') for y in inv)]
json.dump(inv, open('data/inventory.json', 'w'), separators=(',', ':'))
print(len(inv), 'items,', n_cat, 'in the reviewed catalog')
