"""Obscure-top audit: answer-pool shows whose top 5 is (nearly) all obscure.

Known = in the answer pool, OR >= PV_FLOOR 2025 English Wikipedia pageviews, OR rated known in known_ratings.json.
Usage: python3 obscureTopAudit.py [pv_floor]
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tropedScorer import Scorer

HERE = os.path.dirname(os.path.abspath(__file__))
PV_FLOOR = int(sys.argv[1]) if len(sys.argv) > 1 else 150_000

sc = Scorer(os.path.join(HERE, "..", "..", "jsons", "troped_data.json"))
S = sc.D["shows"]; N = len(S); pool = sc.D["dailyLimit"]
wiki = json.load(open(os.path.join(HERE, ".cache", "troped_wiki_summaries_v2.json")))
pv = json.load(open(os.path.join(HERE, ".cache", "wiki_pageviews_2025.json")))
views = np.array([pv.get((wiki.get(str(s["id"])) or {}).get("title", ""), 0) for s in S])
# Agent recognizability ratings (pageviews undercount old and kids shows), if present
rated = {}
rp = os.path.join(HERE, "known_ratings.json")
if os.path.exists(rp):
    rated = json.load(open(rp))
known = np.array([i < pool or views[i] >= PV_FLOOR or rated.get(str(S[i]["id"])) is True for i in range(N)])

top5 = sc.order[:pool, 1:6]
k5 = known[top5].sum(1)
print(f"known = answer pool or >= {PV_FLOOR:,} views: {known.sum()} of {N}")
for k in range(6):
    print(f"  {k} known in top 5: {(k5 == k).sum()}")
bad = [i for i in range(pool) if k5[i] <= 1]
print(f"\n{len(bad)} answer-pool shows with 0-1 known in their top 5 (~ = obscure):")
for i in sorted(bad, key=lambda i: k5[i]):
    print(f"  {S[i]['t']}: " + ", ".join(("" if known[j] else "~") + S[j]["t"] for j in top5[i]))
