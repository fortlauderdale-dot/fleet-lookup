#!/usr/bin/env python3
"""Lock one month of Vector PM on time counts into vector_pm.json.

usage: score_pm.py YYYY-MM start_pm.json end_pm.json [out.json]
start is pm.json built from the report run on the 1st of the month, end the one run on the 1st of the next month.
"""
import json, sys, datetime

def score(month, start, end):
    y, m = int(month[:4]), int(month[5:7])
    first = '%04d-%02d-01' % (y, m)
    after = '%04d-%02d-01' % (y + m // 12, m % 12 + 1)
    def around(d):   # the 1st, or the day before once the shop has closed
        d = datetime.date.fromisoformat(d)
        return (d.isoformat(), (d - datetime.timedelta(days=1)).isoformat())
    if start['run'][:10] not in around(first) or end['run'][:10] not in around(after):
        raise SystemExit('Need reports run at the change of month, %s and %s, got %s and %s' % (first, after, start['run'], end['run']))
    live = lambda r: not r[15] and not r[18]   # skip placeholders and combined rows
    last = {}
    for r in end['items']:
        if live(r):
            last[(r[0], r[1])] = max(last.get((r[0], r[1]), ''), r[13] or '')
    due, on = [], []
    for r in start['items']:
        if not live(r):
            continue
        k, d = (r[0], r[1]), (r[9] or '')[:7]
        done = last.get(k, '')[:7] == month
        if d == month or (d > month and done):   # done early counts 1 of 1 in the month completed
            due.append(k)
            if done:
                on.append(k)
    return {'on': len(on), 'due': len(due), 'missed': sorted('%s %s' % k for k in set(due) - set(on)),
            'locked': datetime.date.today().isoformat()}

if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    month, a, b = sys.argv[1:4]
    out = sys.argv[4] if len(sys.argv) > 4 else 'data/vector_pm.json'
    data = json.load(open(out))
    if month in data:
        raise SystemExit(month + ' is already locked')
    data[month] = score(month, json.load(open(a)), json.load(open(b)))
    json.dump(data, open(out, 'w'), indent=1, sort_keys=True)
    print(month, data[month]['on'], 'of', data[month]['due'])
