# Re-applies the NHTSA based corrections Drew approved on Dec 17, 2026 (year, make, category, class code, drive type, trailer makes, Dodge to Ram).
# Rules are stored per asset in tools/nhtsa_cleanup.json. Safe to run again. Run after loading a fresh export and before tools/build_tags.py.
import json
C = json.load(open('tools/nhtsa_cleanup.json'))
V = json.load(open('data/vehicles.json')); T = json.load(open('data/tags.json'))
n = 0
for x in V:
    c = C.get(x['asset'])
    if not c: continue
    for k, v in c['f'].items():
        if x.get(k) != v: x[k] = v; n += 1
    t = T['assets'].setdefault(x['asset'], [])
    for g in c['tag-']:
        if g in t: t.remove(g)
    for g in c['tag+']:
        if g not in t: t.append(g)
print(n, 'fields changed on', len(C), 'units')
json.dump(V, open('data/vehicles.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(T, open('data/tags.json', 'w'), ensure_ascii=False, separators=(',', ':'))
