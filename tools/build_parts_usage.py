# Builds wo_parts.json and inventory.json from the two Collective Data exports.
# Usage: python3 tools/build_parts_usage.py WorkOrderPartUsage.xlsx InventoryReport.xlsx
# The spreadsheets are not stored in the repo.
import sys, json, math
import pandas as pd

def clean(v):
    # Excel turned a few Type values like "12: 30" into times. Those cannot be recovered, so drop them.
    if v is None or (isinstance(v, float) and math.isnan(v)) or hasattr(v, 'year'):
        return None
    return v

usage = pd.read_excel(sys.argv[1])
inv = pd.read_excel(sys.argv[2])

# Inventory master. Item # is the key. Generic placeholder rows repeat the key, so keep the first row that has a description.
inv_rows, cat_by_item, desc_by_item = [], {}, {}
for r in inv.itertuples(index=False):
    item = str(clean(r[0]) or '').strip()
    if not item:
        continue
    row = {'i': item, 'c': clean(r[1]) or '', 't': clean(r[2]) or '', 'st': clean(r[3]) or '',
           'd': clean(r[4]) or '', 'u': clean(r[5]) or '', 'm': clean(r[6]) or '', 'q': clean(r[7]) or 0}
    inv_rows.append({k: v for k, v in row.items() if v not in ('', 0) or k in ('i',)})
    if row['d'] and item not in cat_by_item:
        cat_by_item[item] = row['c']
        desc_by_item[item] = row['d']

# Work order part usage. Drop report footer rows (Grand Total) and blank rows.
wo = {}
for r in usage.itertuples(index=False):
    n = clean(r[0])
    if not isinstance(n, (int, float)) or clean(r[5]) is None:
        continue
    part = clean(r[2])
    part = None if part is None else str(part)
    if part is None:
        code, desc = '', '(no part listed)'
    elif ':' in part:
        code, desc = [s.strip() for s in part.split(':', 1)]
        if code not in cat_by_item:
            code, desc = '', part.strip()
    elif part.strip() in cat_by_item:
        code = part.strip()
        desc = desc_by_item[code]
    else:
        code, desc = '', part.strip()
    wo.setdefault(str(int(n)), []).append([code, desc, round(float(r[3] or 0), 2), int(r[4]) if r[4] == int(r[4]) else float(r[4]), round(float(r[5]), 2), cat_by_item.get(code, '')])

json.dump(wo, open('data/wo_parts.json', 'w'), separators=(',', ':'))
json.dump(inv_rows, open('data/inventory.json', 'w'), separators=(',', ':'))
print(len(wo), 'work orders,', sum(len(v) for v in wo.values()), 'part lines,', len(inv_rows), 'inventory items')
