"""Japanese illustration dex: count eligible cards per Gen 1 species.
Eligible: Art Rare (AR), Special Art Rare (SAR), Mega Attack Rare, Character Rare (CHR),
Character Super Rare (CSR), plus deck-exclusive secret illustration cards (rarity None/Common, number > set size).
Excluded: Super Rare (regular full art), Ultra Rare (gold), Hyper Rare, Shiny, etc.
"""
import json, glob, os, re, csv, collections
D = os.path.dirname(os.path.abspath(__file__))
__file__ = os.path.join(D, 'analyze.py')
exec(open(os.path.join(D, 'analyze.py')).read().split('KEEP_RAR')[0])
GEN1[GEN1.index('Nidoran♀')] = 'Nidoran F'
GEN1[GEN1.index('Nidoran♂')] = 'Nidoran M'
dex = {g: i + 1 for i, g in enumerate(GEN1)}
ELIG = {'Art Rare': 'AR', 'Special Art Rare': 'SAR', 'Mega Attack Rare': 'MA', 'Character Rare': 'CHR', 'Character Super Rare': 'CSR', 'Super Rare': 'SR', 'Triple Rare': 'RRR', 'Shiny Secret Rare': 'SSR'}
# deck-product secrets that turned out to be gold cards when checked by eye (Start Deck 100 Galarian birds V)
GOLD_DECK_SECRETS = {596040, 596041, 596042}
groups = {str(g['groupId']): g['name'] for g in json.load(open(os.path.join(D, 'jp_groups.json')))['results']}
released = {str(g['groupId']): g['publishedOn'][:10] for g in json.load(open(os.path.join(D, 'jp_groups.json')))['results']}
pats = []
for g in sorted(GEN1, key=len, reverse=True):
    alts = [re.escape(g)]
    if g == 'Nidoran F': alts += ['Nidoran ?♀', 'Nidoran \\(F\\)', 'Nidoran Female']
    if g == 'Nidoran M': alts += ['Nidoran ?♂', 'Nidoran \\(M\\)', 'Nidoran Male']
    if g == "Farfetch'd": alts += ["Farfetch’d"]
    pats.append((g, re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % '|'.join(alts))))
rows = []
for pf in glob.glob(os.path.join(D, 'jp', 'p_*.json')):
    gid = pf.split('_')[-1][:-5]
    try:
        prods = json.load(open(pf))['results']; prices = json.load(open(os.path.join(D, 'jp', f'pr_{gid}.json')))['results']
    except Exception as e:
        continue
    pm = collections.defaultdict(dict)
    for p in prices:
        v = p.get('marketPrice') or p.get('midPrice')
        if v: pm[p['productId']][p['subTypeName']] = v
    for p in prods:
        ext = {e['name']: e['value'] for e in p.get('extendedData', [])}
        rar = ext.get('Rarity') or 'None'; num = ext.get('Number') or ''
        tag = ELIG.get(rar)
        gname = groups.get(gid, '')
        is_booster = re.match(r'(SM\d|S\d|SV\d|M\d|m\d)', gname) and not re.search(r'Deck|Starter|Box', gname)
        if not tag and rar in ('None', 'Common', '') and not is_booster:
            mn = re.search(r'-\s*-?(\d+)\s*/\s*(\d+)\s*$', p['name'])
            m = mn or re.match(r'\s*-?(\d+)\s*/\s*(\d+)', num)
            if m and int(m.group(1)) > int(m.group(2)):
                tag = 'DECK'
        if tag == 'DECK' and p['productId'] in GOLD_DECK_SECRETS:
            continue
        if not tag: continue
        base = re.sub(r'\s*-\s*-?[\w/ ]+$', '', p['name'])
        if re.search(r"(Invitation|Charisma|Help|Transfer|Orders|Energy)\b", base): continue
        is_tt = '&' in base and 'GX' in base          # TAG TEAM GX Pokémon
        mons = [g for g, rx in pats if rx.search(base)]
        if not mons: continue
        if not is_tt: mons = mons[:1]
        kind = 'tt' if is_tt else ('sr' if tag == 'SR' else 'vm' if tag == 'RRR' else 'sh' if tag == 'SSR' else 'base')
        price = min(pm[p['productId']].values()) if pm[p['productId']] else None
        for mon in mons:
            rows.append(dict(dex=dex[mon], mon=mon, tag=tag, kind=kind, name=p['name'], set=groups.get(gid, gid), price=price, pid=p['productId'], date=released.get(gid, '')))
rows.sort(key=lambda r: (r['dex'], r['price'] if r['price'] is not None else 1e9))

# ── Split Super Rares (incl. Tag Team SRs) into plain full arts vs special arts ──
# Scarlet & Violet / Mega era: SR is always the plain full art (special ones are SAR).
# Sun & Moon / Sword & Shield era: when a card has several SRs in one set, the highest number is the
# special art and the lower ones are plain; a lone SR is plain. Checked by eye; exceptions below.
SPECIAL_OVERRIDES = {574945, 572640}   # Vileplume GX (Dream League, with Erika); Eevee & Snorlax GX 106/095
def _era(s):
    s = s.split(':')[0]
    return 'old' if s.startswith('SM') or re.match(r'S\d', s) else 'new'
_num = lambda n: int(re.search(r'(\d+)/', n).group(1)) if re.search(r'(\d+)/', n) else 0
_base = lambda n: re.sub(r'\s*-\s*[\d/]+.*$', '', n).strip()
_groups = collections.defaultdict(dict)
for r in rows:
    if r['kind'] in ('sr', 'tt'):
        _groups[(r['set'], _base(r['name']))][r['pid']] = r
special = set()
for (s, _), d in _groups.items():
    L = sorted(d.values(), key=lambda r: _num(r['name']))
    if _era(s) == 'old' and len(L) > 1:
        special.add(L[-1]['pid'])
special |= SPECIAL_OVERRIDES
for r in rows:
    r['art'] = ('special' if r['pid'] in special else 'plain') if r['kind'] in ('sr', 'tt') else ''
with open(os.path.join(D, 'jp_illustration_dex.csv'), 'w') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
by = collections.defaultdict(list)
for r in rows: by[r['dex']].append(r)
with open(os.path.join(D, 'jp_illustration_dex_counts.csv'), 'w') as f:
    w = csv.writer(f); w.writerow(['dex', 'pokemon', 'options', 'cheapest', 'cheapest_card'])
    for i, g in enumerate(GEN1, 1):
        L = [r for r in by[i] if r['price']]
        c = min(L, key=lambda r: r['price']) if L else None
        w.writerow([i, g, len(by[i]), f"{c['price']:.2f}" if c else '', f"{c['name']} ({c['set']})" if c else ''])
print(len(rows), 'eligible cards;', sum(1 for i in range(1, 152) if by[i]), 'of 151 species covered')
