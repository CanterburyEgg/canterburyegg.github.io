"""Shared headless-browser plumbing for the animation checks (Playwright + local file serving).
Pages load three.js from the jsdelivr CDN; we serve it from vendor_three/ (gitignored, 1.4 MB copy of
three@0.169.0 build/ + examples/jsm). Rendering needs WebGL, so run these outside the sandbox."""
import os, mimetypes
from urllib.parse import unquote
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
VENDOR = os.path.join(HERE, 'vendor_three')
CDN = 'https://cdn.jsdelivr.net/npm/three@0.169.0/'
BASE = 'http://local.test/'

def _serve(route, path):
    if not os.path.isfile(path): return route.fulfill(status=404, body='nf')
    ctype = 'text/javascript' if path.endswith('.js') else (mimetypes.guess_type(path)[0] or 'application/octet-stream')
    route.fulfill(status=200, body=open(path, 'rb').read(), headers={'Content-Type': ctype})

def handler(route):
    u = route.request.url
    if u.startswith(CDN): return _serve(route, os.path.join(VENDOR, u[len(CDN):].split('?')[0]))
    if u.startswith(BASE): return _serve(route, os.path.join(REPO, unquote(u[len(BASE):].split('?')[0])))
    if 'fonts.g' in u: return route.continue_()
    route.abort()

def open_page(p, path, w=900, h=700):
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': w, 'height': h})
    pg.on('pageerror', lambda e: print('PAGEERROR', e))
    pg.route('**/*', handler)
    pg.goto(BASE + path)
    pg.wait_for_function('window.__ready', timeout=40000)
    return b, pg
