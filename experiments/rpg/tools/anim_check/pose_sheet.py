"""Large key-pose sheet of a clip on the real character, from the anim lab.
  python3 pose_sheet.py out.png <clip or role> <tool or -> [preset]
  env VIEWS=nearfront,near,side,front,three,back,close   TIMES=0.0,0.35,0.62 (seconds into the clip)
Look at it big and close: small strips hid every problem the user spotted."""
import os, sys
from PIL import Image
from playwright.sync_api import sync_playwright
from harness import open_page
out, clip = sys.argv[1], sys.argv[2]
tool = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != '-' else ''
preset = sys.argv[4] if len(sys.argv) > 4 else 'courier'
S = 520
times = [float(x) for x in os.environ.get('TIMES', '0.0,0.35,0.62,0.78,0.92,1.13').split(',')]
views = os.environ.get('VIEWS', 'nearfront,near').split(',')
tiles = []
with sync_playwright() as p:
    b, pg = open_page(p, f'experiments/rpg/tests/_anim_lab.html?preset={preset}', S, S)
    for v in views:
        for t in times:
            pg.evaluate(f"() => {{ window.__lab.play('{clip}', {repr(tool) if tool else 'null'}, 1, 0); window.__lab.step(0.02); window.__lab.step({t}); window.__lab.render('{v}'); }}")
            pg.screenshot(path='/tmp/_pose.png'); tiles.append(Image.open('/tmp/_pose.png').copy())
    b.close()
sheet = Image.new('RGB', (S * len(times), S * len(views)))
for i, t in enumerate(tiles): sheet.paste(t, ((i % len(times)) * S, (i // len(times)) * S))
sheet.save(out); print('saved', out)
