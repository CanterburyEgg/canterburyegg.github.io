import json, glob, os, re, csv
D = os.path.dirname(os.path.abspath(__file__))
GEN1 = """Bulbasaur Ivysaur Venusaur Charmander Charmeleon Charizard Squirtle Wartortle Blastoise Caterpie Metapod Butterfree Weedle Kakuna Beedrill Pidgey Pidgeotto Pidgeot Rattata Raticate Spearow Fearow Ekans Arbok Pikachu Raichu Sandshrew Sandslash Nidoran♀ Nidorina Nidoqueen Nidoran♂ Nidorino Nidoking Clefairy Clefable Vulpix Ninetales Jigglypuff Wigglytuff Zubat Golbat Oddish Gloom Vileplume Paras Parasect Venonat Venomoth Diglett Dugtrio Meowth Persian Psyduck Golduck Mankey Primeape Growlithe Arcanine Poliwag Poliwhirl Poliwrath Abra Kadabra Alakazam Machop Machoke Machamp Bellsprout Weepinbell Victreebel Tentacool Tentacruel Geodude Graveler Golem Ponyta Rapidash Slowpoke Slowbro Magnemite Magneton Farfetch'd Doduo Dodrio Seel Dewgong Grimer Muk Shellder Cloyster Gastly Haunter Gengar Onix Drowzee Hypno Krabby Kingler Voltorb Electrode Exeggcute Exeggutor Cubone Marowak Hitmonlee Hitmonchan Lickitung Koffing Weezing Rhyhorn Rhydon Chansey Tangela Kangaskhan Horsea Seadra Goldeen Seaking Staryu Starmie Mr._Mime Scyther Jynx Electabuzz Magmar Pinsir Tauros Magikarp Gyarados Lapras Ditto Eevee Vaporeon Jolteon Flareon Porygon Omanyte Omastar Kabuto Kabutops Aerodactyl Snorlax Articuno Zapdos Moltres Dratini Dragonair Dragonite Mewtwo Mew""".split()
GEN1 = [g.replace('_', ' ') for g in GEN1]
KEEP_RAR = ['Illustration', 'Ultra Rare', 'Trainer Gallery', 'Galarian Gallery', 'Mega Hyper', 'Hyper Rare', 'Mega Attack', 'Black White Rare', 'Ace Spec']
rows = []
for pf in glob.glob(os.path.join(D, 'p_*.json')):
    gid = pf.split('_')[-1][:-5]
    try:
        prods = json.load(open(pf))['results']
        prices = json.load(open(os.path.join(D, f'pr_{gid}.json')))['results']
    except Exception as e:
        print('skip', gid, e); continue
    pm = {}
    for p in prices:
        pm.setdefault(p['productId'], []).append(p)
    for p in prods:
        ext = {e['name']: e['value'] for e in p.get('extendedData', [])}
        rar = ext.get('Rarity', '')
        name = p['name']
        if not any(k in rar for k in KEEP_RAR) and 'Full Art' not in name and not (gid in ('3172','3068','3020','17674','17689')):
            continue
        base = re.sub(r'\s*-\s*[\w/ ]+$', '', name)
        mon = None
        for g in GEN1:
            if re.search(r'(^|[\s\'’])' + re.escape(g) + r'($|[\s\'’])', base) or base.startswith(g):
                mon = g; break
        if not mon and 'Nidoran' in base: mon = 'Nidoran'
        if not mon: continue
        for pr in pm.get(p['productId'], []):
            m = pr.get('marketPrice') or pr.get('midPrice')
            if m is None: continue
            rows.append(dict(set=p.get('groupId'), gid=gid, name=name, mon=mon, rarity=rar, num=ext.get('Number', ''), sub=pr['subTypeName'], market=m, low=pr.get('lowPrice')))
setnames = {str(g['groupId']): g['name'] for g in json.load(open(os.path.join(D, 'groups.json')))['results']}
for r in rows: r['setname'] = setnames.get(r['gid'], r['gid'])
rows.sort(key=lambda r: r['market'])
with open(os.path.join(D, 'gen1_art.csv'), 'w') as f:
    w = csv.DictWriter(f, fieldnames=['market', 'low', 'mon', 'name', 'rarity', 'num', 'setname', 'sub', 'gid'], extrasaction='ignore')
    w.writeheader(); w.writerows(rows)
print(len(rows), 'rows')
