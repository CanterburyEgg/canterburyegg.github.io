"""Guessability audit: does every show have enough well-known shows in its top 10?

Well-known = in the daily answer pool OR >= PV_FLOOR English Wikipedia pageviews in 2025.
Usage: python3 guessabilityAudit.py [data.json]
"""
import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tropedScorer import Scorer

HERE = os.path.dirname(os.path.abspath(__file__))
PV_FLOOR = 250_000

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "jsons", "troped_data.json")
sc = Scorer(path)
D = sc.D
S = D["shows"]
N = len(S)
pool = D["dailyLimit"]

wiki = json.load(open(os.path.join(HERE, ".cache", "troped_wiki_summaries_v2.json")))
pv = json.load(open(os.path.join(HERE, ".cache", "wiki_pageviews_2025.json")))
views = np.zeros(N)
for i, s in enumerate(S):
    w = wiki.get(str(s["id"])) or {}
    views[i] = pv.get(w.get("title", ""), 0)
known = np.array([i < pool or views[i] >= PV_FLOOR for i in range(N)])
ntp = np.array([len(s["tp"]) for s in S])

top10 = sc.order[:, 1:11]
k10 = known[top10].sum(1)

print(f"{N} shows, {pool} answer pool, {known.sum()} well-known (pool or >= {PV_FLOOR:,} PV)")
print("\nTrope count distribution:")
c = Counter(ntp)
for k in sorted(c):
    print(f"  {k:2d} tropes: {c[k]:4d}   avg well-known in top10: {k10[ntp == k].mean():.1f}")

for label, rows in (("Answer pool", range(pool)), ("Guess-only", range(pool, N))):
    rows = np.array(list(rows))
    print(f"\n{label}: well-known neighbors in top 10")
    for lo, hi in ((0, 2), (3, 4), (5, 7), (8, 10)):
        m = ((k10[rows] >= lo) & (k10[rows] <= hi)).sum()
        print(f"  {lo}-{hi}: {m:4d}")

# Which shows clog other shows' top 10s while being obscure (chaff)?
inbound = Counter()
for i in range(N):
    for j in top10[i]:
        if not known[j]:
            inbound[j] += 1
print("\nObscure shows appearing in the most top 10s:")
for j, cnt in inbound.most_common(40):
    print(f"  {cnt:3d}  {S[j]['t']} ({S[j]['y']}, {ntp[j]} tropes, {int(views[j]):,} PV)")

print("\nAnswer-pool shows with < 5 well-known neighbors:")
bad = [i for i in range(pool) if k10[i] < 5]
for i in sorted(bad, key=lambda i: k10[i]):
    print(f"  {k10[i]}  {S[i]['t']} ({ntp[i]} tropes): " + ", ".join(
        ("" if known[j] else "~") + S[j]["t"] for j in top10[i]))
