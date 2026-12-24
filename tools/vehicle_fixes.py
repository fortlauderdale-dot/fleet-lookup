# Direct corrections Drew asked for in vehicles.json. Run once after loading a fresh export, then run tools/build_tags.py.
import json, re
V = json.load(open('data/vehicles.json'))
out = []; n = 0
for x in V:
    if x['asset'].strip().upper() == 'T0136 15 TON LIFT TEST': continue   # test record, removed
    t = x.get('type') or ''
    if re.search(r'\d#', t):
        x['type'] = re.sub(r'(\d)#', r'\1 lbs', t); n += 1                  # lift capacity is in pounds
    out.append(x)
print(len(V) - len(out), 'removed,', n, 'lift types changed to lbs')
json.dump(out, open('data/vehicles.json', 'w'), ensure_ascii=False, separators=(',', ':'))
