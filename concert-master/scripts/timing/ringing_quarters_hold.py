"""Ringing quarters hold: a walking quarter note (written 0.45-0.64s -- the notes order_and_fuse_ties cuts to 0.32s so
they don't flip between hold and tap) that still rings in the recording right up to the next note is held; one that
dies away stays a tap. The test listens to the note's own pitch (any octave, +-1 semitone): its level over the last 40%
of the time to the next note, against its level just after the attack, must stay within 8 dB, with 0.45s+ to the next
note. Ride 1:04 F D, 1:17 K J F, 1:24.6 F and the repeat's F D at 1:26.8 / 1:27.4, Sevens 1:31 F and 3:26 J ring on
(-6 to +3 dB) and are held; Sevens' riff J77s at 3:07 / 3:15 / 3:23 / 3:30 and Ride 1:18.5's D die away (-10 to
-16 dB) and stay taps. User, Dec 7: "I don't really want corrections here, I want to figure out why the rules aren't
producing the proper holds", "the F in the JF Dh section should be held. The same is true for both the F and D in the
repeat", "1:17: the K J F D walkdown looks like holds, with potential exception of the D which clips in the audio",
"3:07.5: this note is definitively clipped".
"""
import numpy as np

PERC = ("timp", "drum", "perc", "cymbal", "snare", "tam", "gong", "glock", "xylo", "marimba", "vibra", "mallet",
        "bell", "chime", "triangle", "tambourine", "wood", "clap", "cajon", "cowbell")
SR = 22050


def _rings(librosa, y, t, nt, m):
    a, b = max(0, int((t - 0.05) * SR)), min(len(y), int((nt + 0.05) * SR))
    if b - a < 2048:
        return None
    hop = 256
    C = np.abs(librosa.cqt(y[a:b], sr=SR, hop_length=hop, fmin=librosa.midi_to_hz(24), n_bins=84))
    tt = (a / SR) + np.arange(C.shape[1]) * hop / SR
    best = None
    for mm in (m - 12, m, m + 12):
        k = mm - 24
        if k < 1 or k >= 83:
            continue
        e = C[k - 1:k + 2].max(0)
        early_m, late_m = (tt >= t + 0.03) & (tt < t + 0.15), (tt >= t + 0.6 * (nt - t)) & (tt < nt - 0.02)
        if not early_m.any() or not late_m.any():
            continue
        early, late = e[early_m].mean(), e[late_m].mean()
        if best is None or early > best[1]:
            best = (20 * np.log10(late / (early + 1e-12) + 1e-12), early)
    return None if best is None else best[0]


def _set(mo, k, t, nt, sd):
    while len(mo[k]) < 9:
        mo[k].append(0)
    mo[k][8] = 1
    mo[k][1] = round(max(float(mo[k][1]), t + min(sd, nt - t - 0.015)), 4)


def run(ns):
    mo, warped, y = ns.get("melody_out"), ns.get("warped"), ns.get("audio_22k")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or y is None:
        return
    import librosa
    n = len(mo)
    cand = {}  # k -> rings (bool), for every walking quarter with room to hold
    for k in range(n - 1):
        w = warped[k]
        sd = float(w.get("score_dur", 0) or 0)
        if not (0.45 <= sd <= 0.64) or any(p in str(w.get("staff", "")).lower() for p in PERC):
            continue
        t, nt = float(mo[k][0]), float(mo[k + 1][0])
        if nt - t - 0.015 < 0.3:
            continue
        # (a same-length quarter that holds anyway -- already marked, or long enough on its own -- counts as a held
        # vote in its passage: Arabesque 2:52-3:23, the horns' figure ends on a 60 held at 2:52 / 3:01 / 3:10 but
        # tapped at 3:20, and its answers at 2:54 / 3:03 / 3:13 / 3:22 split; user, Dec 7: "You check it for
        # inconsistencies, apply the rules, and see if your inconsistencies are patched")
        if (len(mo[k]) > 8 and mo[k][8] == 1) or float(mo[k][1]) - t >= 0.5:
            cand[k] = True
            continue
        r = _rings(librosa, y, t, nt, int(mo[k][2])) if nt - t >= 0.45 else None
        cand[k] = r is not None and r >= -8.0
    # (one passage's quarters of the same written length -- each within 6s of the last (a figure that comes round every
    # ~4.7s, Arabesque's horns at 2:52-3:23, is one passage), whichever part plays them, so a
    # line handed from one part to the next counts as one: Ride 1:47.5-1:49.2, the clarinet's quarter then the oboes'
    # three; user, Dec 7: "these four quarters all play the same amount and should ALL be held" -- all go the way most of
    # them ring, so a
    # repeating figure holds every time or never: Sevens 1:31-1:40, the trumpets' quarter in each D J _ figure held at
    # 1:31 / 1:33 / 1:38 but tapped at 1:35 / 1:37; 2:49-2:54, the tenor sax's K J K held, then K held and F J tapped;
    # user, Dec 7: "this introduced what looks like a real inconsistency at the 1:31 section", "another inconsistency
    # with the patterns at 2:52". Ties hold.)
    done = 0
    keys = sorted(cand)
    # (passages chained at 4s and at 6s -- a quarter promoted in either keeps its hold, so widening the window for
    # Arabesque's horns didn't drop Sevens 0:42's approved hold)
    promoted = set(k for k in keys if cand[k])
    for window in (4.0, 6.0):
        i = 0
        while i < len(keys):
            grp = [keys[i]]
            while i + 1 < len(keys) and abs(float(warped[keys[i + 1]]["score_dur"]) - float(warped[grp[0]]["score_dur"])) <= 0.1 * float(warped[grp[0]]["score_dur"]) \
                    and float(mo[keys[i + 1]][0]) - float(mo[grp[-1]][0]) <= window:
                i += 1
                grp.append(keys[i])
            i += 1
            # (a quarter that rings on its own holds either way: the vote only adds holds, it never takes one away --
            # Ride 1:49.2's F72 rings but most of its passage dies away; user, Dec 7: "the Ride moment that's lost at
            # 1:49 is the only change that seems incorrect")
            if 2 * sum(cand[k] for k in grp) >= len(grp) and any(cand[k] for k in grp):
                promoted.update(grp)
    for k in sorted(promoted):
        _set(mo, k, float(mo[k][0]), float(mo[k + 1][0]), float(warped[k]["score_dur"]))
        done += 1
    # (by-ear exceptions: <song>_corrections.json "taps" [{time, midi}] -- a note the performer cuts short, e.g. to
    # breathe, stays a tap even where its passage holds)
    sp = ns.get("score_path")
    if sp is not None:
        import json
        from pathlib import Path
        corr = Path(__file__).resolve().parents[1] / f"{sp.stem.lower()}_corrections.json"
        if corr.exists():
            for tp in json.loads(corr.read_text(encoding="utf-8")).get("taps", []):
                for k in range(n):
                    if abs(float(mo[k][0]) - float(tp["time"])) < 0.03 and int(mo[k][2]) == int(tp["midi"]) and len(mo[k]) > 8 and mo[k][8] == 1:
                        mo[k][8] = 0
                        mo[k][1] = round(min(float(mo[k][1]), float(mo[k][0]) + 0.32), 4)
                        done -= 1
    if done:
        print(f"    -> ringing quarters hold: {done}")
