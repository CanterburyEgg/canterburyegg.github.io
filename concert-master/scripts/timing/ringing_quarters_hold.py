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
    # (a note in a repeated-note riff -- the same note (any octave) struck 5+ times in a row, at least once quickly
    # (under 0.35s) -- stays as it is: the riff is played detached, so these rules don't hold it, by vote or by
    # echo. Gnome Village II 0:07.3 D35 D35 D35 D35 D35 and 0:33.5 J30 J78 J78 J78 J78, the final F71+J75 chords at
    # 2:50.5-2:52.5; Sea Shanty II 0:45.9-0:47.0 J69 x6 and the F64 F64 F64 after. User, Dec 7: "the Ds at 0:07~
    # are taps. Same with the Js at 0:33.5", "the hold at the very end is wrong", "the JJJ taps at 0:45 shouldn't be
    # holds at all; same with the F at the end of that phrase". Slow repeats aren't riffs: Sea Shanty 0:23.0 / 0:23.6
    # J73 J73 J73 (0.6s apart) and 0:43.4 / 0:44.0 J69 J69 hold, and so does a quick pair: Sea Shanty
    # 0:06.8's K74 J74, and Arabesque's horn figure, whose 3-4 repeats (J65 J65 J65 J65 at 3:28.3) hold at the end.)
    ev = []  # [onset, [rows]]
    for k in range(n):
        if ev and float(mo[k][0]) - ev[-1][0] < 0.03:
            ev[-1][1].append(k)
        else:
            ev.append([float(mo[k][0]), [k]])
    pcs = [{int(mo[k][2]) % 12 for k in e[1]} for e in ev]
    riff = set()
    i = 0
    while i < len(ev):
        j = i
        common = set(pcs[i])
        while j + 1 < len(ev) and common & pcs[j + 1]:
            common &= pcs[j + 1]
            j += 1
        if j >= i + 4 and any(ev[q + 1][0] - ev[q][0] < 0.35 for q in range(i, j)):
            for q in range(i, j + 1):
                riff.update(ev[q][1])
        i = j + 1 if j > i else i + 1
    # (...and a riff's last note keeps its tap where the same figure comes back without the riff after it: the same
    # three notes, gaps within 25%, ending on it. Sea Shanty II 0:57.2's F64 ends J69 J69 F64 like 0:47.6, whose F
    # starts the F64 riff (only a riff's first note is matched: the figure leading into it); user, Dec 7: "yes, make this last note a tap")
    st0 = [float(r[0]) for r in mo]
    starts_run = [r for r in sorted(riff) if r >= 2 and int(mo[r - 1][2]) % 12 != int(mo[r][2]) % 12]
    for k in range(2, n):
        if k in riff:
            continue
        for r in starts_run:
            if r < 2 or int(mo[r][2]) != int(mo[k][2]):
                continue
            if all(int(mo[k - q][2]) == int(mo[r - q][2]) for q in (1, 2)) and \
                    all(abs((st0[k - q + 1] - st0[k - q]) - (st0[r - q + 1] - st0[r - q])) <= 0.25 * max(st0[k - q + 1] - st0[k - q], st0[r - q + 1] - st0[r - q]) for q in (1, 2)) and \
                    len({int(mo[k - q][2]) for q in (0, 1, 2)}) >= 2:
                riff.add(k)
                break
    promoted -= riff
    for k in sorted(promoted):
        _set(mo, k, float(mo[k][0]), float(mo[k + 1][0]), float(warped[k]["score_dur"]))
        done += 1
    # (a theme that comes back: the same three notes in the same rhythm and pace, elsewhere in the piece -- a note held
    # in one statement is held in the other, if it has 0.4s+ to the next note (Sevens' F has 0.41-0.45s), whatever its written length, and the
    # copies chain (a statement that gained a hold passes it on). Jupiter 0:28.8 / 5:34.7, 0:25.4 / 5:31.2, the opening
    # tune's quarters held the first time but not at the reprise; 7:15.0 / 7:19.0 F, 1:21.0 / 1:22.5 D, the horns' J at
    # 0:28.8 against the K at 5:52.9 / 6:36.4, 0:50.9 J against 0:51.8 / 1:15.3; Sevens 0:34.9 / 0:42.7 / 0:58.1 /
    # 1:02.0 / 1:49.6, the J F D figure's F. User, Dec 7: "Q1b: this is a legitimate missing hold", "Q3b/c: also look
    # like legit misses", "I think hold all five, for Sevens". Repeated-note riffs are left alone.)
    import statistics
    st = [float(r[0]) for r in mo]
    ioi = [st[q + 1] - st[q] for q in range(n - 1)] + [9.0]
    pace = lambda k: statistics.median(ioi[max(0, k - 4):k + 4])
    # (held as the chart plays it: after the 0.13s release gap a marked note holds with 0.3s left, an unmarked one needs
    # 0.56s -- so a note marked but cut short, or long but unmarked with the next note close behind, counts as a tap here
    # and gets marked with its partner's length: Jupiter 7:19.0's F is 0.64s long with the next note 0.66s on, 1:22.5)
    def held(k):
        nxt = st[k + 1] if k + 1 < n else st[k] + 9.0
        usable = min(float(mo[k][1]) - st[k], nxt - st[k] - 0.13)
        return usable >= (0.3 if (len(mo[k]) > 8 and mo[k][8] == 1) else 0.56)
    by_pitch = {}
    for k in range(n):
        by_pitch.setdefault(int(mo[k][2]), []).append(k)

    def same_figure(a, b):
        for s0 in (-2, -1, 0):
            ia, ib = a + s0, b + s0
            if min(ia, ib) < 0 or max(ia, ib) + 2 >= n:
                continue
            if len({int(mo[ia + q][2]) for q in range(3)}) < 2:
                continue
            if all(int(mo[ia + q][2]) == int(mo[ib + q][2]) for q in range(3)) and \
                    all(abs(ioi[ia + q] - ioi[ib + q]) <= 0.25 * max(ioi[ia + q], ioi[ib + q]) for q in range(2)):
                return True
        return False

    echoed = set()
    changed = True
    while changed:
        changed = False
        for a in range(n - 1):
            # (notes restored verbatim from an approved chart are left to statements_hold_alike, which copies whole
            # statements into them -- echoing here first cut Arabesque 3:29.4's restored J short)
            sf = str(warped[a].get("staff", "")).lower()
            if a in echoed or a in riff or held(a) or "restored" in sf or any(p in sf for p in PERC):
                continue
            t, nt = st[a], st[a + 1]
            if nt - t < 0.4:
                continue
            # (...and only a note written to fill at least half its gap: one written short with a rest after it is
            # played short whatever the other statement does -- Jupiter 0:21.55's D55 (0.25 written, 0.75 to the next
            # note), Sevens 1:53.4 / 2:01.1's euphonium K49 (0.12 written, 0.85 to the next); user, Dec 7: "this note
            # is not held in the audio", "this is a tap, not a hold". The echoes kept fill 53-86%: Jupiter 0:51.8's J76, 0.5 written in 0.94, holds like 0:50.9.)
            if float(warped[a].get("score_dur", 0) or 0) < 0.5 * (nt - t):
                continue
            for b in by_pitch[int(mo[a][2])]:
                if b != a and held(b) and same_figure(a, b) and abs(pace(a) - pace(b)) <= 0.3 * max(pace(a), pace(b)):
                    hl = float(mo[b][1]) - st[b]
                    _set(mo, a, t, nt, max(float(warped[a].get("score_dur", 0) or 0), hl))
                    echoed.add(a)
                    done += 1
                    changed = True
                    break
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
