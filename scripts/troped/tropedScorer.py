"""Vectorized Python port of troped.html computeRankingsForTarget.

Usage:
  python3 tropedScorer.py jsons/troped_data.json "DuckTales" "Over the Garden Wall" ...
  python3 tropedScorer.py A.json --compare B.json "Show" ...   (old vs new top 10)
  python3 tropedScorer.py A.json --hubs                        (shows in the most top 10s)
"""
import base64
import json
import sys

import numpy as np


class Scorer:
    def __init__(self, path):
        D = json.load(open(path))
        self.D = D
        S = D["shows"]
        N = len(S)
        self.N = N
        self.titles = [s["t"] for s in S]
        self.idx = {}
        for i, s in enumerate(S):
            self.idx.setdefault(s["t"].lower(), i)

        tIdf = np.array(D["tropeIdf"], dtype=np.float64)
        T = np.zeros((N, len(tIdf)))
        for i, s in enumerate(S):
            for tid, tw in zip(s["tp"], s["tw"]):
                T[i, tid] = tw / 100 * tIdf[tid]
        raw = np.linalg.norm(T, axis=1)
        b, med = D.get("tropeNormB", 1.0), D.get("tropeMedNorm", 0)
        piv = (1 - b) * med + b * raw if (b < 1 and med > 0) else raw
        piv[piv <= 0] = 1
        M = np.zeros_like(T)
        for i, s_ in enumerate(S):
            for tid in s_.get("mj", []):
                M[i, tid] = 1
        if "levelW" in D:
            mm, x, MM = D["levelW"]
            raw = np.sqrt((T ** 2 * (mm + (MM - mm) * M)).sum(axis=1))
            med = D["effMedNorm"]
        else:
            mm, x, MM = 1.0, 1.0, 1.0
        piv = (1 - b) * med + b * raw if (b < 1 and med > 0) else raw
        piv[piv <= 0] = 1
        U = T / piv[:, None]
        Um = U * M
        sim = mm * (U @ U.T) + (x - mm) * (Um @ U.T + U @ Um.T) + (MM - 2 * x + mm) * (Um @ Um.T)
        self.simTrope = np.clip(sim, 0, 1)

        sgIdf = np.array(D["sgIdf"])
        G = np.zeros((N, len(sgIdf)))
        for i, s in enumerate(S):
            for g in s["sg"]:
                G[i, g] = sgIdf[g]
        n = np.linalg.norm(G, axis=1); n[n == 0] = 1
        G /= n[:, None]
        simSg = G @ G.T

        F = np.array(D["fmtCompat"])
        f = np.array([s["f"] for s in S])
        simFmt = F[f][:, f]
        rt = np.array([s["rt"] for s in S])
        simRt = (rt[:, None] == rt[None, :]).astype(float)
        r = np.array([s["r"] for s in S]) / 100
        simRat = 1 - np.abs(r[:, None] - r[None, :])
        y = np.array([s["y"] for s in S], dtype=float)
        simYear = np.exp(-np.abs(y[:, None] - y[None, :]) / 24)
        countries = sorted({c for s in S for c in s["co"]})
        ci = {c: k for k, c in enumerate(countries)}
        C = np.zeros((N, len(countries)))
        for i, s in enumerate(S):
            for c in s["co"]:
                C[i, ci[c]] = 1
        inter = C @ C.T
        cnt = C.sum(1)
        union = cnt[:, None] + cnt[None, :] - inter
        simOrigin = np.where(union > 0, inter / np.maximum(union, 1), 0)
        simOrigin[(cnt[:, None] == 0) | (cnt[None, :] == 0)] = 0
        self.simDna = 0.42 * simSg + 0.26 * simFmt + 0.12 * simRt + 0.10 * simRat + 0.07 * simYear + 0.03 * simOrigin

        R1 = np.zeros((N, N))
        for i, s in enumerate(S):
            for j, w in s["r1"]:
                R1[i, j] = w / 100
        mutual = np.minimum(R1, R1.T)
        oneway = np.maximum(R1, R1.T)
        simRecDir = 0.65 * mutual + 0.35 * oneway
        recIdf = np.array(D["recIdf"])
        Rm = np.zeros((N, len(recIdf)))
        for i, s in enumerate(S):
            for rc in s["rc"]:
                Rm[i, rc] = recIdf[rc]
        n = np.linalg.norm(Rm, axis=1); n[n == 0] = 1
        Rm /= n[:, None]
        simRec2 = Rm @ Rm.T
        crs = sorted({c for s in S for c in s["cr"]})
        cri = {c: k for k, c in enumerate(crs)}
        Cr = np.zeros((N, max(1, len(crs))))
        for i, s in enumerate(S):
            for c in s["cr"]:
                Cr[i, cri[c]] = 1
        simCreator = ((Cr @ Cr.T) > 0).astype(float)
        cw = np.minimum(0.55 * simRecDir + 0.45 * np.minimum(1, simRec2 * 2.5) + 0.35 * simCreator, 1)
        simCowatch = cw * (0.35 + 0.65 * np.maximum(self.simTrope, self.simDna))

        dim = D["embDim"]
        i8 = np.frombuffer(base64.b64decode(D["embB64"]), dtype=np.int8).astype(np.float64).reshape(N, dim)
        n = np.linalg.norm(i8, axis=1); n[n == 0] = 1
        E = i8 / n[:, None]
        rk = np.array(D["embRk"])
        csls = 2 * (E @ E.T) - rk[:, None] - rk[None, :]
        simEmb = np.clip((csls - D["embP5"]) / (D["embP99"] - D["embP5"]), 0, 1)

        self.cw, self.simEmb, self.simOrigin = cw, simEmb, simOrigin
        self.fam = np.zeros((N, N))
        self.gate = np.array(D["fmtGate"])[f][:, f] if "fmtGate" in D else np.ones((N, N))
        if "originGate" in D:
            dom = np.array([bool(set(s_["co"]) & set(D["domestic"])) for s_ in S])
            self.gate = self.gate * np.where(dom[:, None] != dom[None, :], D["originGate"], 1.0)
        self.T, self.M = T, M
        hub = np.array(D["hubPen"])
        cw0, cw1, cw2, cw3 = D.get("compW", [0.48, 0.26, 0.16, 0.10])
        tot = cw0 * self.simTrope + cw1 * self.simDna + cw2 * simCowatch + cw3 * simEmb
        if "linkW" in D:
            lf, ln, lc = D["linkW"]
            F = np.zeros((N, N))
            for i, s_ in enumerate(S):
                for j, w in s_.get("fm", []):
                    F[i, j] = w / 100
            nets = [s_.get("n") or "" for s_ in S]
            NW = np.array([[D["netW"].get(a, 0) if a and a == b else 0 for b in nets] for a in nets]) if N < 4000 else 0
            np.fill_diagonal(NW, 0)
            CRd = simCreator.copy(); np.fill_diagonal(CRd, 0)
            tot = tot + lf * F + ln * NW + lc * CRd
        if "fmtGate" in D:
            tot = tot * np.array(D["fmtGate"])[f][:, f]
        if "originGate" in D:
            dom = np.array([bool(set(s_["co"]) & set(D["domestic"])) for s_ in S])
            tot = tot * np.where(dom[:, None] != dom[None, :], D["originGate"], 1.0)
        tot = tot - 0.15 * (hub[:, None] + hub[None, :])
        if "famSteps" in D:
            steps = D["famSteps"]
            for i, s_ in enumerate(S):
                fam = [j for j, w in s_.get("fm", [])]
                if not fam:
                    continue
                fam.sort(key=lambda j: -tot[i, j])
                for r, j in enumerate(fam):
                    if tot[i, j] > 0:
                        tot[i, j] *= steps[min(r, len(steps) - 1)]
        np.fill_diagonal(tot, 999)
        self.score = tot
        self.order = np.argsort(-tot, axis=1, kind="stable")

    def combine(self, wt=0.48, wd=0.26, wc=0.16, we=0.10, hub_k=0.15, sim_trope=None, wo=0.0, wf=0.0):
        """Recombine components with new weights (hub penalty recomputed like the build). Returns score matrix."""
        st = self.simTrope if sim_trope is None else sim_trope
        cow = self.cw * (0.35 + 0.65 * np.maximum(st, self.simDna))
        tot = (wt * st + wd * self.simDna + wc * cow + we * self.simEmb + wo * self.simOrigin + wf * self.fam) * self.gate
        t2 = tot.copy(); np.fill_diagonal(t2, -999)
        hub = np.sort(t2, axis=1)[:, -15:].mean(axis=1)
        tot = tot - hub_k * (hub[:, None] + hub[None, :])
        np.fill_diagonal(tot, 999)
        return tot

    def trope_sim(self, level_w=(0.7, 1.0, 1.3), b=None):
        D = self.D
        b = D.get("tropeNormB", 1.0) if b is None else b
        mm, x, MM = level_w
        T, M = self.T, self.M
        raw = np.sqrt((T ** 2 * (mm + (MM - mm) * M)).sum(axis=1))
        med = float(np.median(raw[raw > 0]))
        piv = (1 - b) * med + b * raw
        piv[piv <= 0] = 1
        U = T / piv[:, None]; Um = U * M
        return np.clip(mm * (U @ U.T) + (x - mm) * (Um @ U.T + U @ Um.T) + (MM - 2 * x + mm) * (Um @ Um.T), 0, 1)

    def find(self, title):
        t = title.lower()
        if t in self.idx:
            return self.idx[t]
        for k, v in self.idx.items():
            if k.startswith(t):
                return v
        raise KeyError(title)

    def top(self, title, k=10):
        i = self.find(title)
        return [self.titles[j] for j in self.order[i, 1:k + 1]]

    def rank_of(self, target, guess):
        i, j = self.find(target), self.find(guess)
        return int(np.where(self.order[i] == j)[0][0]) + 1

    def hubs(self, k=10, limit=40, pool=None):
        counts = np.zeros(self.N, dtype=int)
        rows = range(self.N) if pool is None else range(pool)
        for i in rows:
            for j in self.order[i, 1:k + 1]:
                counts[j] += 1
        top = np.argsort(-counts)[:limit]
        return [(self.titles[j], int(counts[j])) for j in top]


if __name__ == "__main__":
    args = sys.argv[1:]
    sc = Scorer(args.pop(0))
    other = None
    if args and args[0] == "--compare":
        args.pop(0)
        other = Scorer(args.pop(0))
    if args and args[0] == "--hubs":
        for t, c in sc.hubs():
            print(f"{c:4d}  {t}")
        sys.exit()
    for t in args:
        print(f"\n== {t}")
        a = sc.top(t)
        if other:
            b = other.top(t)
            for x, z in zip(a, b):
                print(f"  {x:<40} | {z}")
        else:
            for x in a:
                print("  " + x)
