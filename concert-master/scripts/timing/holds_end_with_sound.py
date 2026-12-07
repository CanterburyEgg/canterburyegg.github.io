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
        ref = sm[(tt >= t + 0.1) & (tt < t + 0.3)]
        if not len(ref):
            continue
        db = 20 * np.log10(sm / (np.median(ref) + 1e-12) + 1e-12)
        j_end = int(np.searchsorted(tt, e))
        for j in np.where((tt >= t + 0.3) & (tt < played_end))[0]:
            seg = db[j:min(j + run_n, j_end)]
            if len(seg) and (seg < -12).all():
                w = float(tt[j])
                # (a cutoff, not a fade: the mix was still near full level (within 4 dB) in the 0.4s before -- Mars
                # 3:24.5's long chord thins out over ~3s, the band leaving and the rest ringing on, and keeps its hold;
                # user, Dec 7: "There's still sound lingering, it's just not the full band")
                if db[(tt >= w - 0.4) & (tt < w)].max() < -4:
                    break
                if played_end - w >= 0.1:
                    r[1] = round(w, 4)
                    cut += 1
                break
    if cut:
        print(f"    -> holds end with the sound: {cut}")
