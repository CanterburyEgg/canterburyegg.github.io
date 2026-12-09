"""Holds end with the sound: a long hold (1s+) ends where the recording fades -- the whole mix, smoothed over ~0.1s,
falls 12 dB below its level just after the attack (0.1-0.3s in, so a drum hit or accent on the attack doesn't count)
and stays there for 0.3s (or to the hold's end). Any cut of 0.1s+ counts: Ride 2:45.7 (2.78s held, cut at
2.54s) and Mars 7:12.7 (1.41s, cut at 1.27s) are true cutoffs too; user, Dec 7: "the first two are true cutoffs". Mars 7:32.6 / 7:37.5 / 7:41.2 / 7:46.1, the closing G's: held 1.1-1.5s, the
orchestra stops after 0.85-1.1s. Only a cutoff counts (the mix was within 4 dB of full 0.4s before):
a long diminuendo, where the band thins out and the rest rings on, keeps its hold (Mars 3:24.5). User, Dec 6: "the ending holds outlast the sound" (in the hold audit as a rule).
"""
import numpy as np

SR = 22050
HOP = 256


def run(ns):
    mo, y = ns.get("melody_out"), ns.get("audio_22k")
    if not isinstance(mo, list) or y is None:
        return
    import librosa
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=HOP)[0]
    sm = np.convolve(rms, np.ones(9) / 9, mode="same")
    tt = np.arange(len(sm)) * HOP / SR
    run_n = int(0.3 * SR / HOP)
    # the held note's pitch band (its semitone and the ones either side, plus the upper note of a trill), smoothed
    C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.midi_to_hz(24), n_bins=84))
    n_fr = min(C.shape[1], len(sm))

    def _band(r):
        m = int(r[2]) - 24
        hi = m + (3 if len(r) > 9 and r[9] == 1 else 2)
        if m - 1 < 0 or hi > 84:
            return None
        b = C[m - 1:hi, :n_fr].max(0)
        out = np.convolve(b, np.ones(9) / 9, mode="same")
        return np.pad(out, (0, len(sm) - n_fr), constant_values=out[-1] if len(out) else 0)
    cut = 0
    starts = sorted(float(q[0]) for q in mo)
    import bisect
    for r in mo:
        t, e = float(r[0]), float(r[1])
        # (the hold as played ends 0.13s before the next note: a cut that doesn't reach inside that changes nothing you
        # play, only the chord voicing around it -- Mars 7:12.7, played 1.25s, sound cut at 1.27s)
        k = bisect.bisect_right(starts, t + 0.05)
        played_end = min(e, starts[k] - 0.13) if k < len(starts) else e
        if e - t < 1.0:
            continue
        j_end = int(np.searchsorted(tt, e))
        cuts = []
        # (two tests: the whole mix, and the held note's own pitch -- a solo note can stop while the band plays on:
        # Arabesque 0:41.3, the flute's trilled G ends at 0:43.4 under the continuing band, the mix only 6 dB down;
        # user, Dec 8: "the D trill ends at ~0:43.5. Should be a candidate for 'chop holds when the audio cuts out'")
        for ci, curve in enumerate((sm, _band(r))):
            if curve is None:
                continue
            ref = curve[(tt >= t + 0.1) & (tt < t + 0.3)]
            if not len(ref):
                continue
            db = 20 * np.log10(curve / (np.median(ref) + 1e-12) + 1e-12)
            for j in np.where((tt >= t + 0.3) & (tt < played_end))[0]:
                seg = db[j:min(j + run_n, j_end)]
                if len(seg) and (seg < -12).all():
                    w = float(tt[j])
                    # (a cutoff, not a fade: the level was still near full (within 4 dB) in the 0.4s before -- Mars
                    # 3:24.5's long chord thins out over ~3s, the band leaving and the rest ringing on, and keeps its
                    # hold; user, Dec 7: "There's still sound lingering, it's just not the full band")
                    # (the note's own pitch must have sounded steadily up to the cut, never dipping 15 dB: a
                    # multi-tongued note keeps dropping out between strokes, and those gaps aren't an ending --
                    # Mercury 0:32.3, the piccolo's tongued high E, keeps its 9s; user, Dec 8: "It should be held the
                    # original amount; it's a piccolo multi-tonguing")
                    steady = ci == 0 or db[(tt >= t + 0.3) & (tt < w)].min() >= -15
                    if steady and db[(tt >= w - 0.4) & (tt < w)].max() >= -4 and played_end - w >= 0.1:
                        cuts.append(w)
                    break
        if cuts:
            r[1] = round(min(cuts), 4)
            cut += 1
    if cut:
        print(f"    -> holds end with the sound: {cut}")
