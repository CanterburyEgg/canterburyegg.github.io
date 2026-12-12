"""Build pokemon-binder/cn-data.js and art/cn/*.jpg: Simplified Chinese exclusive art (not on TCGplayer).
Card list, prices and image URLs in cn_cards.json (from PriceCharting); placements in PLACE below.
Usage: python3 build_cn.py"""
import json, html, re, os
from datetime import datetime
from PIL import Image
import urllib.request, io
D = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(D, '..', '..')) + '/'
os.makedirs(REPO + 'art/cn', exist_ok=True)
SETS = {'151-collect': 'CSV2C: 151 Collect', 'gem-pack': 'CBB1C: Gem Pack Vol. 1', 'gem-pack-2': 'CBB2C: Gem Pack Vol. 2',
        'gem-pack-3': 'CBB3C: Gem Pack Vol. 3', 'gem-pack-4': 'CBB4C: Gem Pack Vol. 4', 'gem-pack-5': 'CBB5C: Gem Pack Vol. 5',
        'gem-pack-6': 'CBB6C: Gem Pack Vol. 6', 'gem-pack-7': 'CBB7C: Gem Pack Vol. 7', 'promo': 'SV-P: Chinese Promo'}
# name -> placement. dex: national dex number. season / month (m), extra months (ms), hanafuda (h)
PLACE = {
    'Pikachu #172': dict(dex=25, season='autumn', m=10, cue='Pikachu followed through a dim purple forest by a grinning Gengar'),
    'Pikachu #171': dict(dex=25, season='spring', m=5, cue='Pikachu teasing a Psyduck napping in a sunny green meadow'),
    'Pikachu #173': dict(dex=25, season='spring', m=5, cue='A sunlit clearing full of Pikachu'),
    'Pikachu #170': dict(dex=25, season='spring', cue='Pikachu leaping across a bright, breezy meadow'),
    'Mew EX #191': dict(dex=151),
    'Mew Ex #3/SV-P': dict(dex=151),
    'Captain Pikachu #709': dict(dex=25),
    'Captain Pikachu #107': dict(dex=25),
    'Eevee #115': dict(dex=133, season='spring', m=5, cue='Eevee in a sunbeam-lit fresh green forest (panorama, part 1)'),
    'Umbreon #615': dict(season='spring', m=5, cue='Umbreon resting in sunbeams through a fresh green forest (panorama)'),
    'Leafeon #715': dict(season='spring', m=5, cue='Leafeon on a branch in a sunlit fresh green forest (panorama)'),
    'Sylveon #915': dict(season='spring', m=5, cue='Sylveon in shafts of light through a fresh green forest (panorama)'),
    'Cubone #407': dict(dex=104, season='autumn', m=11, cue='Cubone on a stone bridge in a lamplit town of red autumn trees'),
    'Gengar #307': dict(dex=94, season='autumn', m=10, cue='Gengar grinning over a night table of sweets and teacups'),
    'Meowth #207': dict(dex=52, season='autumn', m=9, cue='Meowth on a rooftop under a full moon as sky lanterns drift up, Mid-Autumn night',
                        h=[dict(mo=8, role='creature', motif='full moon', note='Huge full moon over a city of rising sky lanterns', conf='high')]),
    'Ceruledge #1507': dict(season='autumn', m=10, cue='Ceruledge, a ghostly knight, in a moonlit blue night town'),
    'Chandelure #1107': dict(season='autumn', m=10, cue='Chandelure glowing in a dim, candlelit haunted interior'),
    'Ponyta #107': dict(dex=77, season='autumn', m=10, cue='Ponyta rearing in a golden autumn meadow while Rapidash grazes'),
    'Applin #1907': dict(season='autumn', m=10, ms=[11], cue='Applin among apples and a fresh apple pie, autumn harvest table'),
    "Misty's Psyduck #307": dict(dex=54, season='summer', m=8, cue='Psyduck and Misty at the pool with a beach ball, high summer'),
}
sel = json.load(open(os.path.join(D, 'cn_cards.json')))
seasons, months, dex = [], [], {}
for x in sel:
    nm = html.unescape(x['name'])
    pl = PLACE.get(nm)
    if not pl:
        continue
    out = REPO + f"art/cn/{x['pc']}.jpg"
    if not os.path.exists(out):  # fetch the PriceCharting scan once, then keep the local copy
        req = urllib.request.Request(x['big'], headers={'User-Agent': 'Mozilla/5.0'})
        src = Image.open(io.BytesIO(urllib.request.urlopen(req).read())).convert('RGB')
        if src.width > 600:
            src = src.resize((600, round(src.height * 600 / src.width)), Image.LANCZOS)
        src.save(out, quality=84, optimize=True)
    date = datetime.strptime(x['date'], '%B %d, %Y').date() if x.get('date') not in (None, 'none') else None
    if date is None:
        date = datetime(2025, 1, 17).date() if x['set'] == '151-collect' else None
    pid = f"cn{x['pc']}"
    base = re.sub(r'\s*\[.*?\]', '', nm)
    name = re.sub(r'\s*#', ' - ', base)
    pr = {'lang': 'cn', 'id': pid, 'name': name, 'set': SETS[x['set']], 'p': x['p'], 'd': date.isoformat() if date else None}
    if pl.get('season'):
        seasons.append({'season': pl['season'], 'conf': 'high', 'cue': pl['cue'], 'prints': [pr]})
    if pl.get('m'):
        r = {'prints': [pr], 'cue': pl['cue'], 'm': pl['m'], 'ms': sorted({pl['m'], *pl.get('ms', [])}), 'ev': 'none', 'conf': 'high'}
        if pl.get('h'):
            r['h'] = pl['h']
        months.append(r)
    if pl.get('dex'):
        dex.setdefault(pl['dex'], []).append({'id': pid, 'p': x['p'], 'd': int(date.strftime('%Y%m%d')) if date else None, 'cn': 1})
open(REPO + 'cn-data.js', 'w').write(
    '// Simplified Chinese exclusive art (not on TCGplayer). Images in art/cn/, prices from PriceCharting.\n'
    'window.CN={seasons:' + json.dumps(seasons, ensure_ascii=False, separators=(',', ':')) +
    ',months:' + json.dumps(months, ensure_ascii=False, separators=(',', ':')) +
    ',dex:' + json.dumps(dex, separators=(',', ':')) + '};\n')
print(len(seasons), 'season arts,', len(months), 'month arts,', {k: len(v) for k, v in dex.items()}, 'dex')
