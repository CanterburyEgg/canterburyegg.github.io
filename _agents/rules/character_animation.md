---
trigger: model_decision
description: "Load whenever creating, fixing, tuning, or reviewing character animations, IK poses, authored clips (authored_clips.js), tool or weapon grips, or the animation sandbox in Second System (experiments/rpg)."
---

# Character Animation: Lessons From the Pickaxe Swing

The two-handed pickaxe swing (Dec 6 to 7) took five rounds to get right. The user caught problems my renders missed, and each one taught a rule. Follow these for every new or reworked animation (chop, maul, spear, and anything after).

## Where things live
- `experiments/rpg/js/authored_clips.js`: clips built in code with IK and baked into a normal AnimationClip per character (`bakeTwoHandSwing`, `PICK_KEYS`). Copy its structure for new swings.
- `experiments/rpg/js/player_character.js`: `CLIPS` (role to clip), `ATTACK_CLIPS`, grips (`GRIP`, `PICK_GRIP` with `slide`, `BLADE_GRIP`, `GUN_GRIP`), `HANDLE_LEN`, and the per-character bake in `createCharacter`.
- `experiments/rpg/tests/animation_sandbox.html`: the user's page for judging animations (`window.__sandbox`). Keep its ACTIONS in sync with how main.js plays things.
- `experiments/rpg/tests/_anim_lab.html`: dev page for renders (`window.__lab`; views include `near` and `nearfront`).
- `experiments/rpg/tools/anim_check/`: `probe_clip.py <action>` (clearance, jerk, head wobble numbers) and `pose_sheet.py` (large key poses). These need WebGL, so run them with BypassSandbox. `vendor_three/` is gitignored. If it's missing, re-download three@0.169.0 `build/` and `examples/jsm` into it.
- The UAL library has no two-handed tool clips. Anything two-handed has to be authored.

## Verify with numbers, then with big close renders
1. **Measure before looking.** Run `probe_clip.py` and keep the before and after numbers. The approved pick swing measures: arm to head ≥ 0.13 m from the head center (≥ 0.17 for anything passing in front of the face), hand to torso ≥ 0.17, wrist speed change max ≈ 1.2 m/s per frame, mean head turn ≈ 30°/s.
2. **Render big and close.** Use `pose_sheet.py` with `VIEWS=nearfront,near,side` at about 520 px per tile, timed at the risky moments (lift, top, downswing, strike). Small strips hid every flaw the user found.
3. **Check at least three bodies:** default male (courier), a slim female (botanist), and a heavy short male (hermit). Short arms broke grips that worked on the default body.
4. **Then check in game** on a real node or target (scripted with `window.__game`).
5. When showing the user, ask which moment looks off (lift, top, downswing, strike) and what's wrong. Their eye beats my renders.

## Rules the swing taught
- **Loops must not have a seam.** Choices carried frame to frame (grip spin, elbow swivel) make the last frame differ from the first, so the clip snaps once per loop. Bake a warm-up lap and record the second lap. A single-frame wrist speed spike in the probe means a seam.
- **One smooth curve through the key poses.** Per-segment easing stops the hands at every key and reads as jerky. Use a looping Catmull-Rom (Hermite) spline. Real pauses only belong at the top of a windup and after impact.
- **Smooth anything picked from a discrete search**, such as head duck angles or grip angles. Average it over the loop, or it wobbles. Then add a light smoothing pass on upper-body tracks only; leave the legs alone so the feet stay planted.
- **Hold the head steady.** Blend its facing about halfway toward one steady gaze, so the spine can bend and twist under it without the head bobbing.
- **Scale key positions from the standing shoulder height**, measured before the stance clip crouches the body. Scaling from the crouched pose shrank the whole swing.
- **Keep targets reachable.** The arms are short (≈ 0.52 m plus palm). Clamp both hand targets toward the shoulders when out of reach. Prefer moving the keys so the clamp rarely fires, because unreachable keys silently land somewhere else, often inside the head.
- **Solve grips per hand from anatomy**, not by mirroring rotations. Express the right grip in hand anatomy terms (toward the fingers, pinky to index, palm normal) and re-express it in the left hand's anatomy. The first try put each hand on the wrong side, so the arms crossed and the left elbow folded in.
- **Pick the right hand's spin about the handle** so the forearm comes from the right shoulder. Choose the left hand's spin about the handle for the most natural forearm, weighted toward last frame's choice.
- **Close the free hand's fingers.** Stance clips only curl the weapon hand; copy that curl to the other hand.
- **Keep arms out of the head and body.** Choose the elbow's swivel around the shoulder-to-wrist line for clearance. Keep the hands well out in front until they're above the head. Stand the torso up mid-swing (the Sword_Idle stance already hunches forward), and bend only after the hands pass the face. Let the head duck a little, smoothed.
- **Real swing paths:** up one side, over the same shoulder, down through the middle. The hands never come back up the way they went down.

## Workflow
- Small focused edits to the key table, then probe and render after each. Don't stack untested changes.
- If stopping mid-fix, commit a clearly labeled WIP and leave a handoff note (what's fixed, what's left, how to check).
