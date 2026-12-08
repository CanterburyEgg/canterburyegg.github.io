"""Fetch official Pokémon artwork (PokeAPI sprites) and shrink it to small WebP files for the binder.

Usage: python3 scripts/fetch_art.py [source_dir]
  source_dir: optional folder of already-downloaded {n}.png files (skips the download).
Output: ../art/{n}.webp (256px, transparent background)
"""
import os, sys, urllib.request
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'art')
SRC = 'https://cdn.jsdelivr.net/gh/PokeAPI/sprites@master/sprites/pokemon/other/official-artwork/{n}.png'
os.makedirs(OUT, exist_ok=True)
local = sys.argv[1] if len(sys.argv) > 1 else None

total = 0
for n in range(1, 152):
    if local:
        img = Image.open(os.path.join(local, f'{n}.png'))
    else:
        with urllib.request.urlopen(SRC.format(n=n), timeout=30) as r:
            from io import BytesIO
            img = Image.open(BytesIO(r.read()))
    img = img.convert('RGBA')
    bbox = img.getbbox()          # trim empty margins so every Pokémon fills its pocket evenly
    if bbox: img = img.crop(bbox)
    img.thumbnail((256, 256), Image.LANCZOS)
    canvas = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    canvas.paste(img, ((256 - img.width) // 2, (256 - img.height) // 2), img)
    path = os.path.join(OUT, f'{n}.webp')
    canvas.save(path, 'WEBP', quality=84, method=6)
    total += os.path.getsize(path)
print(f'wrote 151 images to {OUT} ({total / 1024:.0f} KB total)')
