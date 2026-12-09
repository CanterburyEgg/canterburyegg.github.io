"""Build dex-data.js for the Pokédex page.

Inputs (in ../data):
  jp_illustration_dex.csv  - eligible Japanese AR / SAR / Mega Attack / CHR / CSR / deck-secret cards,
                             plus Super Rares (kind=sr), TAG TEAM GX Super Rares (kind=tt) and VMAX/VSTAR Triple Rares (kind=vm);
                             Super Rares carry art=special|plain
  promos_verified.csv      - promos checked by eye as full-illustration cards
  curated_full_arts.csv    - hand-picked cards whose rarity label undersells them (shown under Full Arts)
  en_illustration_dex.csv  - the English equivalents (IR / SIR / Mega Attack / Trainer & Galarian Gallery, plus the same
                             sr / tt / vm buckets), built by en_dex.py
  en_promos_verified.csv   - English promos checked by eye as full-illustration cards (e.g. Charmander SVP 044)
Output:
  ../dex-data.js           - window.DEX = [{n, name, c:[colour1, colour2], cards:{jp:[{id, p, d?, k?}], en:[...]}}...]
                             p = market price or null; d = release date YYYYMMDD;
                             k = 'sa' | 'fa' | 'te' | 'tt' | 'ttfa' | 'vm' | 'sh', omitted for base cards (te = Tera full art,
                             listed in tera_full_arts.csv; sh = shiny full art)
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

SOURCES = {
    'jp': ('jp_illustration_dex.csv', 'promos_verified.csv', 'curated_full_arts.csv'),
    'en': ('en_illustration_dex.csv', 'en_promos_verified.csv'),
}
KEYS = {('sr', 'special'): 'sa', ('sr', 'plain'): 'fa', ('tt', 'special'): 'tt', ('tt', 'plain'): 'ttfa'}

cards = {lang: {i: {} for i in range(1, 152)} for lang in SOURCES}

# Tera full arts (crystal backgrounds) picked out by eye: their own toggle, so they can show without the plain full arts
TERA = set()
_tera = os.path.join(DATA, 'tera_full_arts.csv')
if os.path.exists(_tera):
    TERA = {(r['lang'], int(r['pid'])) for r in csv.DictReader(open(_tera, encoding='utf-8'))}
for lang, files in SOURCES.items():
    for fn in files:
        path = os.path.join(DATA, fn)
        if not os.path.exists(path):
            continue
        for r in csv.DictReader(open(path, encoding='utf-8')):
            price = round(float(r['price']), 2) if r.get('price') else None   # None = no market price yet
            kind, art = r.get('kind') or 'base', r.get('art') or ''
            # toggle key: sa = special-art Super Rare, fa = plain full art, tt / ttfa = Tag Team special / plain, vm = VMAX/VSTAR
            k = KEYS.get((kind, art), kind if kind in ('vm', 'sh') else 'base')
            if (lang, int(r['pid'])) in TERA:
                k = 'te'
            d = int(r['date'].replace('-', '')) if r.get('date') else None   # release date as YYYYMMDD
            cards[lang][int(r['dex'])][int(r['pid'])] = (price, k, d)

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


def card_list(lang, i):
    cs = []
    for pid, (p, k, d) in cards[lang][i].items():
        c = {'id': pid, 'p': p}
        if d: c['d'] = d
        if k != 'base': c['k'] = k
        cs.append(c)
    cs.sort(key=lambda c: (c['p'] is None, c['p'] or 0))   # cheapest first, unpriced last
    return cs


dex = []
for i, name in enumerate(NAMES, 1):
    entry = {'n': i, 'name': name, 'cards': {lang: card_list(lang, i) for lang in SOURCES}}
    pal = palette(i)
    if pal: entry['c'] = pal
    dex.append(entry)

out = os.path.join(ROOT, 'dex-data.js')
with open(out, 'w', encoding='utf-8') as f:
    f.write('window.DEX=' + json.dumps(dex, ensure_ascii=False, separators=(',', ':')) + ';\n')
for lang in SOURCES:
    print(f'{lang}: {sum(len(d["cards"][lang]) for d in dex)} cards across {sum(1 for d in dex if d["cards"][lang])} Pokémon')
print(f'wrote {out}')
