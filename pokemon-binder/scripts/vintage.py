import json, os, collections
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vint')
SETS = {'604': 'Base Set (Unlimited)', '1663': 'Base Set (Shadowless)', '635': 'Jungle', '630': 'Fossil'}
out = {}
for gid, sname in SETS.items():
    prods = json.load(open(f'{D}/p_{gid}.json'))['results']
    prices = json.load(open(f'{D}/pr_{gid}.json'))['results']
    pm = collections.defaultdict(dict)
    for p in prices:
        if p.get('marketPrice'): pm[p['productId']][p['subTypeName']] = p['marketPrice']
    cards = []
    subs = collections.Counter()
    for p in prods:
        ext = {e['name']: e['value'] for e in p.get('extendedData', [])}
        num = ext.get('Number')
        if not num: continue
        for s in pm[p['productId']]: subs[s] += 1
        cards.append((num, p['name'], ext.get('Rarity'), pm[p['productId']]))
    print(f'\n===== {sname}: {len(cards)} cards; subtypes {dict(subs)}')
    out[gid] = cards
    for edition in (['1st Edition', '1st Edition Holofoil'], ['Unlimited', 'Unlimited Holofoil', 'Normal', 'Holofoil']):
        vals = []
        for num, name, rar, pr in cards:
            v = [pr[s] for s in edition if s in pr]
            if v: vals.append((min(v), name, num, rar))
        if not vals: continue
        vals.sort(reverse=True)
        tot = sum(v for v, *_ in vals)
        print(f'  [{edition[0]}] priced {len(vals)}/{len(cards)}  TOTAL ${tot:,.0f}')
        for k in (3, 5, 10, 16):
            print(f'     minus top {k:2}: ${tot - sum(v for v, *_ in vals[:k]):,.0f}')
        hol = [x for x in vals if 'Holo' in (x[3] or '')]
        print(f'     minus all holos ({len(hol)}): ${tot - sum(x[0] for x in hol):,.0f}')
        print('     top 16:', '; '.join(f'{n} ({num}) ${v:,.0f}' for v, n, num, r in vals[:16]))
