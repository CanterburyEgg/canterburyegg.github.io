"""English illustration dex: same buckets as jp_dex.py, built from TCGplayer's English Pokémon category.

kind/art buckets (match the page's toggles):
  base           Illustration Rare, Special Illustration Rare, Mega Attack Rare, Trainer Gallery / Galarian Gallery cards
  sr  + special  "(Alternate Full Art)" / "(Alternate Art Secret)"
  sr  + plain    "(Full Art)"; Scarlet & Violet / Mega era full-art ex ("Ultra Rare" numbered past the set)
  tt  + special  TAG TEAM alternate arts;  tt + plain: TAG TEAM full arts
  vm             regular VMAX / VSTAR / V-UNION
Excluded: regular GX / V / ex, gold & rainbow "(Secret)", shiny, radiant, hyper.
Output: en_illustration_dex.csv (dex, mon, tag, kind, art, name, set, price, low, pid)
"""
import json, glob, os, re, csv, collections
D = os.path.dirname(os.path.abspath(__file__))
__file__ = os.path.join(D, 'analyze.py')
exec(open(os.path.join(D, 'analyze.py')).read().split('KEEP_RAR')[0])
GEN1[GEN1.index('Nidoran♀')] = 'Nidoran F'
GEN1[GEN1.index('Nidoran♂')] = 'Nidoran M'
dex = {g: i + 1 for i, g in enumerate(GEN1)}
groups = {str(g['groupId']): g['name'] for g in json.load(open(os.path.join(D, 'groups.json')))['results']}
released = {str(g['groupId']): g['publishedOn'][:10] for g in json.load(open(os.path.join(D, 'groups.json')))['results']}
pats = []
for g in sorted(GEN1, key=len, reverse=True):
    alts = [re.escape(g)]
    if g == 'Nidoran F': alts += ['Nidoran ?♀', 'Nidoran \\(F\\)']
    if g == 'Nidoran M': alts += ['Nidoran ?♂', 'Nidoran \\(M\\)']
    if g == "Farfetch'd": alts += ["Farfetch’d"]
    pats.append((g, re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % '|'.join(alts))))

def classify(p, rar, num, gname):
    name = p['name']
    gallery = 'Gallery' in gname
    newera = re.match(r'(SV|ME)', gname) is not None
    if rar in ('Illustration Rare', 'Special Illustration Rare', 'Mega Attack Rare'):
        return 'base', ''
    # shiny full arts: Hidden Fates / Shining Fates Shiny Vault GX & V, Shining Legends, Paldean Fates shiny ex
    if rar == 'Shiny Ultra Rare' or (rar == 'Shiny Holo Rare' and re.search(r'\b(GX|V|VMAX)\b', name)):
        return 'sh', ''
    if gallery and rar in ('Ultra Rare', 'Holo Rare', 'Secret Rare', 'Rare'):
        return 'base', ''                                   # Trainer Gallery / Galarian Gallery
    if rar in ('Ultra Rare', 'Secret Rare'):
        if 'Alternate Full Art' in name or 'Alternate Art Secret' in name:
            return 'sr', 'special'
        if '(Secret)' in name:
            return None                                     # gold / rainbow
        if 'Full Art' in name:
            return 'sr', 'plain'
        if rar == 'Ultra Rare' and re.search(r'\b(VMAX|VSTAR|V-UNION)\b', name):
            return 'vm', ''
        m = re.match(r'(\d+)/(\d+)', num or '')
        if rar == 'Ultra Rare' and newera and m and int(m.group(1)) > int(m.group(2)):
            return 'sr', 'plain'                            # SV/ME full-art ex
    return None

rows = []
for pf in glob.glob(os.path.join(D, 'en', 'p_*.json')):
    gid = pf.split('_')[-1][:-5]
    gname = groups.get(gid, gid)
    prods = json.load(open(pf))['results']
    prices = json.load(open(os.path.join(D, 'en', f'pr_{gid}.json')))['results']
    pm = collections.defaultdict(dict)
    for p in prices:
        pm[p['productId']][p['subTypeName']] = (p.get('marketPrice') or p.get('midPrice'), p.get('lowPrice'))
    for p in prods:
        ext = {e['name']: e['value'] for e in p.get('extendedData', [])}
        rar, num = ext.get('Rarity') or '', ext.get('Number') or ''
        if not num:
            continue
        c = classify(p, rar, num, gname)
        if not c:
            continue
        kind, art = c
        base = re.sub(r'\s*-\s*[\w/ ]+$', '', p['name'])
        base = re.sub(r'\s*\((Full Art|Alternate Full Art|Alternate Art Secret|Secret|\d+)\)', '', base)
        if re.search(r"(Invitation|Charisma|Help|Transfer|Orders|Energy)\b", base):
            continue
        is_tt = '&' in base and 'GX' in base
        mons = [g for g, rx in pats if rx.search(base)]
        if not mons:
            continue
        if not is_tt:
            mons = mons[:1]
        if is_tt and kind == 'sr':
            kind = 'tt'
        # prefer the non-reverse-holo printing's market price; keep its lowest listing too
        pr = pm[p['productId']]
        pick = next((pr[s] for s in ('Holofoil', 'Normal', 'Reverse Holofoil') if s in pr and pr[s][0]), (None, None))
        for mon in mons:
            rows.append(dict(dex=dex[mon], mon=mon, tag=rar, kind=kind, art=art, name=p['name'], set=gname,
                             price=pick[0], low=pick[1], pid=p['productId'], date=released.get(gid, '')))

rows.sort(key=lambda r: (r['dex'], r['price'] if r['price'] is not None else 1e9))
with open(os.path.join(D, 'en_illustration_dex.csv'), 'w') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
k = collections.Counter((r['kind'], r['art']) for r in rows)
print(len(rows), 'rows;', len({r['dex'] for r in rows}), 'species;', dict(k))
print('base species:', len({r['dex'] for r in rows if r['kind'] == 'base'}))
