"""Build pokemon-binder/months-data.js from the month/hanafuda audits (audit.json, recall.json)
plus the by-eye decisions in decisions.json. Usage: python3 build_months.py
"""
import json, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
S = HERE + '/'
REPO = os.path.abspath(os.path.join(HERE, '..', '..')) + '/'
m = json.load(open(S + 'master.json'))
idx2art = {a['idx']: a['art'] for a in m['arts']}
prints = {}
for c in m['cards']:
    prints.setdefault(c['art'], []).append(c)

def load(name):
    p = S + name
    return json.load(open(p)) if os.path.exists(p) else {'months': {}, 'hanafuda': []}

a1, a2 = load('audit.json'), load('recall.json')
DEC = json.load(open(S + 'decisions.json')) if os.path.exists(S + 'decisions.json') else {}
RANK = {'high': 0, 'medium': 1, 'low': 2}

# month candidates: first pass wins unless recall is more confident
months = {}
for src in (a1['months'], a2['months']):
    for k, t in src.items():
        i = int(k)
        if i not in months or RANK[t['confidence']] < RANK[months[i]['confidence']]:
            months[i] = {**{'event': 'none'}, **months.get(i, {}), **t}
# hanafuda candidates: dedupe by (idx, month, role)
hana = {}
for h in a1['hanafuda'] + a2['hanafuda']:
    key = (h['idx'], h['month'], h['role'])
    if key not in hana or RANK[h['confidence']] < RANK[hana[key]['confidence']]:
        hana[key] = h

# apply decisions: {"reject_m": [idx...], "reject_h": ["idx:month:role"...], "move_m": {"idx": month}, "add_m": {"idx": [month, cue]},
#                   "add_h": [[idx, month, role, motif, note]]}
rej_m = set(DEC.get('reject_m', []))
rej_h = set(DEC.get('reject_h', []))
# cards may live in several months: recall alternates and moved cards keep their other month too
sec = {}
EXCL = {tuple(x) for x in DEC.get('no_second', [])}
for k, t2 in a2['months'].items():
    i = int(k)
    if i in months and months[i]['month'] != t2['month'] and (i, t2['month']) not in EXCL:
        sec.setdefault(i, set()).add(t2['month'])
for k, mo in DEC.get('move_m', {}).items():
    i = int(k)
    if i in months:
        orig = months[i]['month']
        months[i]['month'] = mo
        if i not in DEC.get('move_only', []):
            sec.setdefault(i, set()).add(orig)
        sec.get(i, set()).discard(mo)
add_rows = []
for k, v in DEC.get('add_m', {}).items():
    # "idx": [month, cue]  or  "idx": [[month, cue], [month, cue]] for several months
    add_rows += [(k, *e) for e in (v if isinstance(v[0], list) else [v])]
for k, mo, cue in add_rows:
    i = int(k)
    if i in months and i not in rej_m and months[i]['month'] != mo:
        # card already has a month: keep it and add the atmosphere month alongside
        sec.setdefault(i, set()).add(mo)
    elif i not in months or i in rej_m:
        rej_m.discard(i)
        months[i] = {'idx': i, 'month': mo, 'event': 'none', 'confidence': 'low', 'cue': cue}
# "cue": {"idx": text} rewrites a card's description (used when a card's month changes)
for k, c in DEC.get('cue', {}).items():
    if int(k) in months:
        months[int(k)]['cue'] = c
for row in DEC.get('add_h', []):
    idx, mo, role, motif, note = row[:5]
    hana[(idx, mo, role)] = {'idx': idx, 'month': mo, 'role': role, 'motif': motif, 'note': note,
                             'confidence': row[5] if len(row) > 5 else 'medium', 'via': 'pokemon'}

arts = {}
for i, t in months.items():
    if i in rej_m:
        continue
    ms = sorted({t['month']} | {x for x in sec.get(i, set()) if (i, x) not in EXCL})
    arts.setdefault(i, {'h': []}).update(m=t['month'], ms=ms, ev=t.get('event', 'none'), conf=t['confidence'], cue=t['cue'])
for (i, mo, role), h in hana.items():
    if f"{i}:{mo}:{role}" in rej_h or f"{i}:{mo}" in rej_h:
        continue
    arts.setdefault(i, {'h': []})['h'].append({'mo': mo, 'role': 'plant' if role == 'plant' else 'creature', 'motif': h['motif'],
                                             'note': h['note'], 'conf': h['confidence']})

# merge EN/JP duplicates listed in decisions ("merge": [[keep_idx, drop_idx], ...])
merge = {b: a for a, b in DEC.get('merge', [])}
out = {}
for i, rec in arts.items():
    root = merge.get(i, i)
    e = out.setdefault(root, {'prints': [], 'h': [], 'm': None, 'ms': [], 'ev': 'none', 'conf': 'low', 'cue': ''})
    e['ms'] = sorted(set(e['ms']) | set(rec.get('ms', [])))
    for k in ('m', 'ev', 'conf', 'cue'):
        if rec.get(k) is not None and (e.get(k) in (None, '', 'none') or root == i):
            e[k] = rec[k]
    seen = {(h['mo'], h['role']) for h in e['h']}
    e['h'] += [h for h in rec['h'] if (h['mo'], h['role']) not in seen]
    for p in prints[idx2art[i]]:
        e['prints'].append({'lang': p['lang'], 'id': p['pid'], 'name': p['name'], 'set': p['set'], 'p': p['price'], 'd': p['date']})

def base(n):
    return re.sub(r'\(.*?\)', '', n.split(' - ')[0]).strip().lower()

res = []
for root, e in out.items():
    e['prints'].sort(key=lambda p: (p['d'] or '', p['lang']))
    if not e['cue']:
        e['cue'] = e['h'][0]['note'] if e['h'] else ''
    r = {'prints': e['prints'], 'cue': e['cue'], 'm': e['m'], 'ms': e['ms'], 'ev': e['ev'], 'conf': e['conf']}
    if e['h']:
        r['h'] = e['h']
    # "theme": {"idx": {"month": "Theme label"}} pins a card to a mood-gallery theme for that month (overrides month-themes.js)
    if DEC.get('theme', {}).get(str(root)):
        r['t'] = DEC['theme'][str(root)]
    r['_idx'] = root
    res.append(r)
res.sort(key=lambda r: (r['m'] or 13, RANK[r['conf']], base(r['prints'][0]['name'])))
for r in res:
    r.pop('_idx')
open(REPO + 'months-data.js', 'w').write('window.MONTHLY={arts:' + json.dumps(res, ensure_ascii=False, separators=(',', ':')) + '};\n')
from collections import Counter
print(len(res), 'artworks', sorted(Counter(x for r in res for x in r['ms']).items()), 'hanafuda', Counter(h['mo'] for r in res for h in r.get('h', [])))
