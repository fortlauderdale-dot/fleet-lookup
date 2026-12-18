#!/usr/bin/env python3
"""Fills oilType, oilCap (oil capacity with filter) and oilSrc on vehicles.json from per make, model, year and engine rules.
Engine size comes from nhtsa.json (dc). Never overwrites an oil type that is already filled. Safe to rerun. --dry previews.
Each rule names where the value came from. Add rules only from a manual, an official capacity chart or a parts lookup."""
import json, sys, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = json.load(open(os.path.join(ROOT, 'vehicles.json')))
N = json.load(open(os.path.join(ROOT, 'nhtsa.json')))
GMT = 'GM TechLink Engine Oil Capacities 2026'
FORD = 'Ford Super Duty and F-150 owner manuals'
MOP = 'Mopar owner handbook'
# (make, model test, years, engine sizes, fuel test, oil, capacity, source)
def m(*p): return lambda s: any(s.startswith(x) for x in p)
def eq(*p): return lambda s: s in p
RULES = [
 ('Chevrolet', m('Tahoe', 'Suburban'), (2021, 2026), ('5.3', '6.2'), None, '0W-20 dexos1', '8.0 qt', GMT),
 ('Chevrolet', m('Tahoe', 'Suburban'), (2018, 2020), ('5.3', '6.2'), None, '0W-20 dexos1', '8.0 qt', 'GM owner manual 2018 to 2020 Tahoe'),
 ('Chevrolet', eq('Silverado 1500'), (2023, 2026), ('2.7',), None, '5W-30 dexos1', '6.0 qt', GMT),
 ('GMC', eq('Sierra', 'Sierra 1500'), (2023, 2026), ('2.7',), None, '5W-30 dexos1', '6.0 qt', GMT),
 ('Chevrolet', eq('Silverado 1500'), (2023, 2026), ('5.3',), None, '0W-20 dexos1', '8.0 qt', GMT),
 ('Chevrolet', eq('Silverado', 'Silverado 1500'), (2017, 2021), ('4.3',), None, '5W-30 dexos1', '6.0 qt', 'GM oil capacity chart 2016 to 2021'),
 ('Dodge', eq('Durango PPV', 'Durango'), (2023, 2025), ('5.7',), None, '0W-20 MS-6395', '7.0 qt', MOP + ' 2023 Durango'),
 ('Jeep', eq('Grand Cherokee'), (2024, 2026), ('3.6',), None, '0W-20 MS-6395', '5.0 qt', MOP + ' 2025 Grand Cherokee'),
 ('Ford', eq('F150', 'F150 PPV'), (2021, 2026), ('2.7', '3.5'), None, '5W-30 WSS-M2C961-A1', '6.0 qt', FORD),
 ('Ford', eq('F150', 'F150 PPV'), (2018, 2020), ('2.7', '3.5'), None, '5W-30', '6.0 qt', FORD),
 ('Ford', eq('F150'), (2018, 2023), ('3.3',), None, '5W-20', '6.0 qt', FORD),
 ('Ford', eq('F250', 'F350'), (2024, 2026), ('6.8',), None, '5W-30 WSS-M2C961-A1', '8.0 qt', 'Ford 2024 Super Duty owner manual'),
 ('Ford', eq('F250', 'F350', 'F450', 'F550'), (2020, 2026), ('7.3',), None, '5W-30 WSS-M2C961-A1', '8.0 qt', 'Ford 2025 and 2026 Super Duty owner manuals'),
 ('Ford', eq('F250', 'F350', 'F450', 'F550'), (2023, 2026), ('6.7',), None, '10W-30 WSS-M2C171-F1', '15.0 qt', 'Ford Super Duty owner manuals 2023 on'),
 ('Ford', eq('F250', 'F350', 'F450', 'F550'), (2017, 2022), ('6.7',), None, '10W-30 WSS-M2C171', '13.0 qt', 'Ford 2016 and 2022 Super Duty owner manuals'),
 ('Ford', eq('F250', 'F350', 'F450', 'F550'), (2017, 2019), ('6.8',), None, '5W-20', '7.0 qt', 'Motorcraft Oil Quick Reference Chart v7 (6.8L 3V F-Super Duty)'),
 ('Ford', eq('F450', 'F550'), (2024, 2026), ('6.8',), None, '5W-30 WSS-M2C961-A1', '8.0 qt', 'Ford 2024 Super Duty owner manual'),
 ('Ford', eq('Explorer PPV'), (2017, 2019), ('3.7',), None, '5W-20', '6.0 qt', 'Motorcraft Oil Quick Reference Chart v7 (3.7L Police Utility)'),
 ('Ford', eq('T150', 'T250', 'T350', 'Transit T250'), (2017, 2019), ('3.7',), None, '5W-20', '6.0 qt', 'Motorcraft Oil Quick Reference Chart v7 (3.7L Transit)'),
 ('Ford', eq('Escape'), (2017, 2019), ('2.5',), None, '5W-20', '5.7 qt', 'Ford Escape owner manual and tech specs'),
 ('Ford', eq('Escape'), (2017, 2019), ('1.5',), None, '5W-20', '4.3 qt', 'Motorcraft Oil Quick Reference Chart v7 (1.5L EcoBoost Escape)'),
 ('Dodge', eq('Charger PPV'), (2016, 2019), ('3.6',), None, '5W-20 MS-6395', '6.0 qt', MOP + ' 2018 Charger'),
 ('Dodge', eq('Charger PPV'), (2016, 2019), ('5.7',), None, '5W-20 MS-6395', '7.0 qt', MOP + ' 2018 Charger'),
 ('Ram', eq('1500'), (2018, 2019), ('3.6',), None, '5W-20 MS-6395', '6.0 qt', MOP + ' 2019 Ram 1500'),
 ('Ram', eq('1500'), (2018, 2019), ('5.7',), None, '5W-20 MS-6395', '7.0 qt', MOP + ' 2019 Ram 1500'),
 ('Nissan', eq('Pathfinder'), (2018, 2026), ('3.5',), None, '0W-20', '5.1 qt', 'Nissan 2018 Pathfinder owner manual (0W-20, 5-1/8 qt)'),
 ('Nissan', eq('Frontier'), (2024, 2026), ('3.8',), None, '0W-20', '5.3 qt', 'Nissan 2024 Frontier owner manual (0W-20, 5-1/4 qt)'),
 ('Nissan', eq('Frontier'), (2016, 2019), ('4.0',), None, '5W-30', '5.4 qt', 'Nissan oil lookup (AMSOIL application guide), confirm in manual'),
 ('Nissan', eq('Altima'), (2017, 2018), ('2.5',), None, '0W-20', '4.9 qt', 'Nissan oil lookup (AMSOIL application guide), confirm in manual'),
 ('Nissan', eq('Altima'), (2019, 2020), ('2.5',), None, '0W-20', '', 'Nissan oil lookup, capacity sources conflict'),
 ('Chevrolet', eq('Malibu'), (2017, 2017), ('1.5',), None, '5W-30 dexos1', '', 'GM bulletin 16-NA-367 and 17019 (LFV 1.5L)'),
 ('Chevrolet', eq('Equinox'), (2023, 2026), ('1.5',), None, '0W-20 dexos1', '4.2 qt FWD, 5.3 qt AWD', GMT),
 ('Ford', eq('F250', 'F350'), (2017, 2022), ('6.2',), None, '5W-30', '7.0 qt', 'Ford 2016 and 2022 Super Duty owner manuals'),
 ('Ford', eq('Explorer PPV'), (2025, 2026), ('3.3',), None, '5W-30', '6.0 qt', 'AMSOIL lookup 2025 Police Interceptor Utility, confirm in manual'),
 ('Ford', eq('Explorer', 'Explorer Active'), (2022, 2026), ('2.3',), None, '5W-30', '', 'Motorcraft Oil Quick Reference Chart (2.3L EB Explorer), capacity sources conflict'),
 ('Ford', eq('Explorer PPV'), (2023, 2026), ('3.0',), None, '5W-30', '6.5 qt', 'Ford 2025 Explorer technical specifications (3.0L EcoBoost)'),
 ('Toyota', eq('Tacoma'), (2024, 2026), ('2.4',), None, '0W-20', '', 'Toyota 2024 Tacoma owner manual (0W-20), capacity sources conflict'),
 ('Freightliner', m('M2-106', 'B2'), (2016, 2027), ('6.7',), None, '15W-40 CK-4', '', 'Cummins B6.7 primary recommendation, capacity depends on oil pan'),
 ('International', m('4300', '7300', 'MV607'), (2016, 2027), ('6.7',), None, '15W-40 CK-4', '', 'Cummins B6.7 primary recommendation, capacity depends on oil pan'),
 ('Toyota', eq('RAV4'), (2019, 2026), ('2.5',), None, '0W-16', '', 'Toyota owner manual (0W-20 acceptable if 0W-16 is not available)'),
 ('Toyota', eq('Camry'), (2018, 2026), ('2.5',), None, '0W-16', '', 'Toyota owner manual (0W-20 acceptable if 0W-16 is not available)'),
]
def main():
    dry = '--dry' in sys.argv
    hit = collections.Counter(); touched = 0
    for v in V:
        if v.get('status') == 'Retired' or v.get('oilType'): continue
        y = str(v.get('year', ''))
        if not y.isdigit(): continue
        y = int(y); dc = (N.get(v['asset']) or {}).get('dc')
        for i, (mk, mt, yr, eng, fu, oil, cap, src) in enumerate(RULES):
            if v['make'] == mk and mt(v['model']) and yr[0] <= y <= yr[1] and dc in eng:
                v['oilType'] = oil; v['oilCap'] = cap; v['oilSrc'] = src
                hit[i] += 1; touched += 1; break
    for i, n in sorted(hit.items()): print(n, RULES[i][0], RULES[i][2], RULES[i][3], RULES[i][5], RULES[i][6])
    print('units updated', touched)
    if not dry:
        json.dump(V, open(os.path.join(ROOT, 'vehicles.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
main()
