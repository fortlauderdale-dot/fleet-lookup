#!/usr/bin/env python3
"""Adds official owner's manual links to manuals.json by make, model and year.
Only official manufacturer links are used (GM, Ford, Mopar). Safe to rerun, never removes existing links.
Usage: python3 tools/build_manuals.py [--dry]"""
import json, sys, re, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GM = 'https://www.chevrolet.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/'
CD = 'https://contentdelivery.ext.gm.com/'
TAHOE = {
 '2019': GM + '2019/Chevrolet/tahoe/2019-chevrolet-suburban-tahoe-owners-manual.pdf',
 '2020': GM + '2020/chevrolet/tahoe-suburban/2020-chevrolet-tahoe-suburban-owners-manual.pdf',
 '2021': GM + '2021/chevrolet/tahoe-suburban/2021-chevrolet-tahoe-suburban-owners-manual.pdf',
 '2022': GM + '2022/chevrolet/tahoe-suburban/2022-chevrolet-tahoe-suburban-owners-manual.pdf',
 '2023': CD + 'bypass/gma-content-api/resources/sites/GMA/content/staging/MANUALS/6000/MA6089/en_US/2.0/23_CHEV_Tahoe_Suburban_OM_en_US_U_84979315B_2022OCT10_2P.pdf',
 '2024': CD + 'content/dam/cope/en_us/public/pdf_assets/active/owners_manuals_browse/24_CHEV_Tahoe_Suburban_OM_en_US_U_85657847D_2025JUN26_4P.pdf',
 '2025': CD + 'bypass/gma-content-api/resources/sites/GMA/content/staging/MANUALS/9000/MA9449/en_US/3.0/25_CHEV_Tahoe_Suburban_OM_en_US_U_17942148C_2025FEB06_3P.pdf',
 '2026': CD + 'content/dam/cope/en_us/public/pdf_assets/active/owners_manuals_browse/2026/chevrolet/26_CHEV_Tahoe_Suburban_OM_en_US_U_19431973C_2026JUN08_3P.pdf'}
SILV = {
 '2024': CD + 'content/dam/cope/en_us/public/pdf_assets/active/owners_manuals_browse/2024/24_CHEV_Silverado_1500_OM_en_US_U_85516379D_2025JUN26_4P.pdf',
 '2025': CD + 'bypass/gma-content-api/resources/sites/GMA/content/staging/MANUALS/9000/MA9258/en_US/2.0/25_CHEV_Silverado_1500_OM_en_US_U_87855274B_2024OCT31_2P.pdf',
 '2026': 'https://www.chevrolet.com/content/dam/chevrolet/na/us/english/index/certified-service/silverado-maintenance-newpage/owner-manuals/26_CHEV_Silverado_1500_OM_en_US_U_86595939C_2026JUN15_3P.pdf'}
MOP = 'https://vehicleinfo.mopar.com/assets/publications/en-us/Dodge/'
FS = 'https://www.fordservicecontent.com/Ford_Content/Catalog/owner_information/'
FP = 'https://www.ford.com/support/vehicle/'
def tpage(slug, y): return 'https://www.toyota.com/owners/warranty-owners-manuals/vehicle/' + slug + '/' + y
MPJ = 'https://vehicleinfo.mopar.com/assets/publications/en-us/Jeep/'
def fpage(slug, y): return FP + slug + '/' + y + '/owner-manuals/'

def links(v):
    mk, m, y = v.get('make',''), v.get('model',''), str(v.get('year',''))
    if not y.isdigit(): return []
    yi = int(y); out = []
    if mk == 'Chevrolet':
        if (m.startswith('Tahoe') or m == 'Suburban') and y in TAHOE:
            out.append((y + ' Tahoe Owner\'s Manual (Chevrolet)', TAHOE[y]))
        elif m == 'Silverado 1500' and y in SILV:
            out.append((y + ' Silverado 1500 Owner\'s Manual (Chevrolet)', SILV[y]))
    elif mk == 'Dodge':
        if m in ('Durango PPV', 'Durango') and y == '2023':
            out.append(('2023 Durango Owner\'s Manual (Mopar)', MOP + '2023/Durango/5622870_23_WD_OM_EN_USC_DIGITAL_E3.pdf'))
            if m == 'Durango PPV': out.append(('2023 Durango Police Supplement (Mopar)', MOP + '2023/Durango/P135111_23_WD_SS_SU_EN_USC_DIGITAL.pdf'))
        elif m == 'Charger PPV':
            if y == '2017': out.append(('2017 Charger Police Supplement (Mopar)', MOP + '2017/Charger/4273.pdf'))
            if y == '2018':
                out.append(('2018 Charger Owner\'s Manual (Mopar)', MOP + '2018/Charger/8633.pdf'))
                out.append(('2018 Charger Police Supplement (Mopar)', MOP + '2018/Charger/8627.pdf'))
            if y == '2021': out.append(('2021 Charger Police Supplement (Mopar)', MOP + '2021/Charger/101686_21_LD_PC_SU_EN_USC_DIGITAL_E1_V2.pdf'))
    elif mk == 'Nissan':
        NT = 'https://owners.nissanusa.com/content/techpub/ManualsAndGuides/'
        ND = 'https://www.nissanusa.com/content/dam/Nissan/us/manuals-and-guides/'
        if m == 'Frontier' and y in ('2017', '2018', '2019'):
            out.append((y + ' Frontier Owner\'s Manual (Nissan)', NT + 'Frontier/' + y + '/' + y + '-Frontier-owner-manual.pdf'))
        elif m == 'Frontier' and y in ('2023', '2024', '2025'):
            out.append((y + ' Frontier Owner\'s Manual (Nissan)', ND + 'frontier/' + y + '/' + y + '-nissan-frontier-owner-manual.pdf'))
        elif m == 'Pathfinder' and y == '2018':
            out.append(('2018 Pathfinder Owner\'s Manual (Nissan)', NT + 'Pathfinder/2018/2018-Pathfinder-owner-manual.pdf'))
        elif m == 'Pathfinder' and y == '2025':
            out.append(('2025 Pathfinder Owner\'s Manual (Nissan)', ND + 'pathfinder/2025/2025-nissan-pathfinder-owner-manual.pdf'))
        elif m == 'Altima' and y == '2018':
            out.append(('2018 Altima Owner\'s Manual (Nissan)', NT + 'Altima/2018/2018-Altima-owner-manual.pdf'))
    elif mk == 'Ram' and m == '1500' and y == '2019':
        out.append(('2019 Ram 1500 Owner\'s Manual (Mopar)', 'https://vehicleinfo.mopar.com/assets/publications/en-us/Ram/2019/1500/9854.pdf'))
    elif mk == 'Toyota' and 2016 <= yi <= 2026:
        sl = {'RAV4': 'rav4', 'Camry': 'camry', 'Tacoma': 'tacoma', 'Sienna': 'sienna', 'Highlander': 'highlander'}.get(m)
        if sl: out.append((y + ' ' + m + ' Owner\'s Manual (Toyota)', tpage(sl, y)))
    elif mk == 'Jeep' and m == 'Grand Cherokee':
        if y == '2025': out.append(('2025 Grand Cherokee Owner Handbook (Mopar)', MPJ + '2025/Grand_Cherokee/103714_45_WL_OH_EN_USC_DIGITAL_E4.pdf'))
        if y == '2024': out.append(('2024 Grand Cherokee Owner Handbook (Mopar)', MPJ + '2024/Grand_Cherokee_L/100621_24_WL_OH_EN_USC_DIGITAL_E3.pdf'))
    elif mk == 'Ford' and 2017 <= yi <= 2026:
        if m.startswith('F150 Lightning'):
            pass
        elif m in ('F150', 'F150 PPV'):
            u = FS + '2025_Ford_F150_P702_OM_ENGLISH_V1.pdf' if y == '2025' else fpage('f150', y)
            out.append((y + ' F-150 Owner\'s Manual (Ford)', u))
        elif m == 'Explorer PPV':
            lab = y + ' Police Interceptor Utility Owner\'s Manual (Ford)'
            if y == '2019': u = FS + '2019-Ford-Police-Interceptor-Owners-Manual-version-1_om_EN-US_08_2018.pdf'
            elif y == '2021': u = FS + '2021-Ford-Police-Interceptor-Utility-Gas-HEV-Owners-Manual-version-1_om_EN-US_08_2020.pdf'
            elif y == '2020': u = FP + 'PoliceInterceptor-Utility/2020/owner-manuals/'
            else: u = fpage('police-interceptor-utility', y)
            out.append((lab, u))
        elif m.startswith('Explorer'):
            out.append((y + ' Explorer Owner\'s Manual (Ford)', fpage('explorer', y)))
        elif m in ('F250', 'F350', 'F450', 'F550'):
            if y == '2017' or (m in ('F450', 'F550') and yi < 2024): return []
            u = fpage('super-duty', y) if yi >= 2024 else fpage('f250', y)
            out.append((y + ' Super Duty Owner\'s Manual (Ford)', u))
        elif (m in ('T150', 'T250', 'T350') or m.startswith('Transit')) and 'Connect' not in m and 'E-' not in m and 'E ' not in m:
            out.append((y + ' Transit Owner\'s Manual (Ford)', fpage('transit', y)))
        elif m == 'Escape':
            if y == '2019': u = FS + '2019-Ford-Escape-Owners-Manual-version-2_OM_EN-US_03_2019.pdf'
            elif y == '2020': u = FS + '2020-Ford-Escape-Gas-HEV-PHEV-Owners-Manual-version-2_om_EN-US_12_2019.pdf'
            else: u = fpage('escape', y)
            out.append((y + ' Escape Owner\'s Manual (Ford)', u))
        elif m == 'Maverick':
            out.append((y + ' Maverick Owner\'s Manual (Ford)', fpage('maverick', y)))
        elif m.startswith('Expedition'):
            out.append((y + ' Expedition Owner\'s Manual (Ford)', fpage('expedition', y)))
    return out

def main():
    dry = '--dry' in sys.argv
    V = json.load(open(os.path.join(ROOT, 'data/vehicles.json')))
    M = json.load(open(os.path.join(ROOT, 'data/manuals.json')))
    L, A = M['L'], M['A']
    idx = {tuple(x): i for i, x in enumerate(L)}
    added = 0; units = 0
    for v in V:
        a = v['asset']
        if a in A: continue
        ls = links(v)
        if not ls: continue
        ix = []
        for lab, url in ls:
            k = (lab, url)
            if k not in idx:
                idx[k] = len(L); L.append([lab, url])
            ix.append(idx[k])
        A[a] = ix; units += 1
    print('units added', units, 'total with manual', len(A), 'links', len(L))
    if not dry:
        json.dump(M, open(os.path.join(ROOT, 'data/manuals.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
main()
