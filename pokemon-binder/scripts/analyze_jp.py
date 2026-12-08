import json, glob, os, re, csv, collections
D = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(D, 'analyze.py')).read().split('KEEP_RAR')[0]
exec(src)
dex = {g: i + 1 for i, g in enumerate(GEN1)}
groups = {str(g['groupId']): g['name'] for g in json.load(open(os.path.join(D, 'jp_groups.json')))['results']}
rows = []; rarities = collections.Counter()
for pf in glob.glob(os.path.join(D, 'jp', 'p_*.json')):
    gid = pf.split('_')[-1][:-5]
    try:
        prods = json.load(open(pf))['results']; prices = json.load(open(os.path.join(D, 'jp', f'pr_{gid}.json')))['results']
    except Exception as e:
        print('skip', gid, e); continue
    pm = {}
    for p in prices: pm.setdefault(p['productId'], []).append(p)
    for p in prods:
        ext = {e['name']: e['value'] for e in p.get('extendedData', [])}
        rar = ext.get('Rarity', ''); rarities[rar] += 1
        if not re.search(r'Art Rare|Character|Super Rare|Ultra Rare|Illustration|Mega Attack|Shiny Super', rar): continue
        base = re.sub(r'\s*-\s*[\w/ ]+$', '', p['name'])
        mon = None
        for g in GEN1:
            if re.search(r'(^|[\s\'’])' + re.escape(g) + r'($|[\s\'’:])', base): mon = g; break
        if not mon and 'Nidoran' in base: mon = 'Nidoran♀' if '♀' in base or 'F' in base else 'Nidoran♂'
        if not mon: continue
        for pr in pm.get(p['productId'], []):
            m = pr.get('marketPrice') or pr.get('midPrice')
            if m is None: continue
            rows.append(dict(market=m, low=pr.get('lowPrice'), mon=mon, dex=dex.get(mon, 0), name=p['name'], rarity=rar, setname=groups.get(gid, gid), sub=pr['subTypeName'], pid=p['productId']))
rows.sort(key=lambda r: r['market'])
with open(os.path.join(D, 'jp_gen1_art.csv'), 'w') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows'); print([r for r in rarities.most_common(40)])
