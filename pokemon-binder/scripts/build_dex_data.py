"""Build dex-data.js for the Pokédex page.

Inputs (in ../data):
  jp_illustration_dex.csv  - eligible Japanese AR / SAR / Mega Attack / CHR / CSR / deck-secret cards,
                             plus Super Rares (kind=sr), TAG TEAM GX Super Rares (kind=tt) and VMAX/VSTAR Triple Rares (kind=vm);
                             Super Rares carry art=special|plain
  promos_verified.csv      - promos checked by eye as full-illustration cards
  curated_full_arts.csv    - hand-picked cards whose rarity label undersells them (shown under Full Arts)
Output:
  ../dex-data.js           - window.DEX = [{n, name, c:[colour1, colour2], cards:[{id, p, k?}]}...] in Pokédex order
                             p = market price or null; k = 'sa' | 'fa' | 'tt' | 'ttfa' | 'vm', omitted for base cards
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'data')

NAMES = """Bulbasaur Ivysaur Venusaur Charmander Charmeleon Charizard Squirtle Wartortle Blastoise Caterpie Metapod
Butterfree Weedle Kakuna Beedrill Pidgey Pidgeotto Pidgeot Rattata Raticate Spearow Fearow Ekans Arbok Pikachu Raichu
Sandshrew Sandslash Nidoran♀ Nidorina Nidoqueen Nidoran♂ Nidorino Nidoking Clefairy Clefable Vulpix Ninetales
Jigglypuff Wigglytuff Zubat Golbat Oddish Gloom Vileplume Paras Parasect Venonat Venomoth Diglett Dugtrio Meowth
Persian Psyduck Golduck Mankey Primeape Growlithe Arcanine Poliwag Poliwhirl Poliwrath Abra Kadabra Alakazam Machop
Machoke Machamp Bellsprout Weepinbell Victreebel Tentacool Tentacruel Geodude Graveler Golem Ponyta Rapidash Slowpoke
Slowbro Magnemite Magneton Farfetch'd Doduo Dodrio Seel Dewgong Grimer Muk Shellder Cloyster Gastly Haunter Gengar
Onix Drowzee Hypno Krabby Kingler Voltorb Electrode Exeggcute Exeggutor Cubone Marowak Hitmonlee Hitmonchan
Lickitung Koffing Weezing Rhyhorn Rhydon Chansey Tangela Kangaskhan Horsea Seadra Goldeen Seaking Staryu Starmie
Mr._Mime Scyther Jynx Electabuzz Magmar Pinsir Tauros Magikarp Gyarados Lapras Ditto Eevee Vaporeon Jolteon Flareon
Porygon Omanyte Omastar Kabuto Kabutops Aerodactyl Snorlax Articuno Zapdos Moltres Dratini Dragonair Dragonite
Mewtwo Mew""".split()
NAMES = [n.replace('_', ' ') for n in NAMES]
assert len(NAMES) == 151, len(NAMES)

cards = {i: {} for i in range(1, 152)}
for fn in ('jp_illustration_dex.csv', 'promos_verified.csv', 'curated_full_arts.csv'):
    path = os.path.join(DATA, fn)
    if not os.path.exists(path):
        continue
    for r in csv.DictReader(open(path, encoding='utf-8')):
        price = round(float(r['price']), 2) if r.get('price') else None   # None = no market price yet
        kind, art = r.get('kind') or 'base', r.get('art') or ''
        # toggle key: sa = special-art Super Rare, fa = plain full art, tt / ttfa = Tag Team special / plain, vm = VMAX/VSTAR
        k = {('sr', 'special'): 'sa', ('sr', 'plain'): 'fa', ('tt', 'special'): 'tt', ('tt', 'plain'): 'ttfa'}.get(
            (kind, art), 'vm' if kind == 'vm' else 'base')
        cards[int(r['dex'])][int(r['pid'])] = (price, k)

def palette(n):
    """Two dominant, reasonably saturated colours from the Pokémon's artwork (art/{n}.webp)."""
    try:
        from PIL import Image
    except ImportError:
        return None
    path = os.path.join(ROOT, 'art', f'{n}.webp')
    if not os.path.exists(path):
        return None
    img = Image.open(path).convert('RGBA').resize((96, 96))
    px = [p[:3] for p in img.getdata() if p[3] > 200]
    # drop outlines/shadows and blown-out highlights
    px = [p for p in px if 45 < sum(p) / 3 < 235] or px
    q = Image.new('RGB', (len(px), 1)); q.putdata(px)
    q = q.quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:18]
    counts = sorted(q.getcolors(), reverse=True)
    def sat(c):
        mx, mn = max(c), min(c)
        return (mx - mn) / (mx or 1)
    cols = [(cnt, tuple(pal[i * 3:i * 3 + 3])) for cnt, i in counts]
    # area matters, but vivid colours read as "the Pokémon's colour" more than greys and dark shadow tones
    def score(cnt, c):
        light = sum(c) / 765
        return cnt * (0.25 + sat(c)) * (0.6 + light)
    ranked = [c for _, c in sorted(cols, key=lambda t: -score(*t))]
    main = ranked[0]
    second = next((c for c in ranked[1:] if sum(abs(a - b) for a, b in zip(c, main)) > 60), ranked[1] if len(ranked) > 1 else main)
    return ['#%02x%02x%02x' % main, '#%02x%02x%02x' % second]


dex = []
for i, name in enumerate(NAMES, 1):
    cs = []
    for pid, (p, k) in cards[i].items():
        c = {'id': pid, 'p': p}
        if k != 'base': c['k'] = k
        cs.append(c)
    cs.sort(key=lambda c: (c['p'] is None, c['p'] or 0))   # cheapest first, unpriced last
    entry = {'n': i, 'name': name, 'cards': cs}
    pal = palette(i)
    if pal: entry['c'] = pal
    dex.append(entry)

out = os.path.join(ROOT, 'dex-data.js')
with open(out, 'w', encoding='utf-8') as f:
    f.write('window.DEX=' + json.dumps(dex, ensure_ascii=False, separators=(',', ':')) + ';\n')
print(f'wrote {out}: {sum(len(d["cards"]) for d in dex)} cards across {sum(1 for d in dex if d["cards"])} Pokémon')
