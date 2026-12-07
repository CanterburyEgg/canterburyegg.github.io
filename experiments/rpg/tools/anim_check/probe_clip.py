"""Numbers for an animation in the sandbox: arm clearance from the head and torso, wrist speed /
acceleration (jerk, loop seams), and how fast the head turns (wobble).
  python3 probe_clip.py [action=mine] [preset id]      e.g. python3 probe_clip.py chop
The approved pick swing (Dec 7) measures: head clearance 0.134 m (upper arms beside the ears at the
top; anything that passes in front of the face should stay >= ~0.17), torso >= 0.17, wrist speed
change max ~1.2 m/s per frame (the impact), mean head turn ~30 deg/s. The old library chop measured
speed change max 9.0 and head turn 49 deg/s before it was reworked."""
import sys, json, math
from playwright.sync_api import sync_playwright
from harness import open_page
action = sys.argv[1] if len(sys.argv) > 1 else 'mine'
preset = sys.argv[2] if len(sys.argv) > 2 else ''
JS = r"""(action) => {
  const c = __sandbox.char; const B = Object.fromEntries(c.mesh.skeleton.bones.map((b) => [b.name, b]));
  const V = () => new (c.root.position.constructor)(), Q = () => new (c.root.quaternion.constructor)();
  const wp = (n) => B[n].getWorldPosition(V());
  const seg = (p, a, b) => { const ab = b.clone().sub(a), t = Math.max(0, Math.min(1, p.clone().sub(a).dot(ab) / ab.lengthSq())); return p.distanceTo(a.clone().add(ab.multiplyScalar(t))); };
  __sandbox.run(action); __sandbox.advance(0.3);
  const rows = [], N = Math.round((c.clipDuration(c.clip) || 1.5) * 30) + 2;
  for (let k = 0; k < N; k++) {
    __sandbox.advance(1 / 30); c.root.updateMatrixWorld(true);
    const hd = wp('Head').add(wp('Head').sub(wp('neck_01')).normalize().multiplyScalar(0.12));
    const arms = [['upperarm_l', 'lowerarm_l'], ['lowerarm_l', 'hand_l'], ['upperarm_r', 'lowerarm_r'], ['lowerarm_r', 'hand_r']];
    const torso = (p) => Math.min(seg(p, wp('pelvis'), wp('spine_02')), seg(p, wp('spine_02'), wp('neck_01')));
    const hq = B.Head.getWorldQuaternion(Q());
    rows.push({ head: Math.min(...arms.map(([a, b]) => seg(hd, wp(a), wp(b)))), tR: torso(wp('hand_r')), tL: torso(wp('hand_l')), r: wp('hand_r').toArray(), l: wp('hand_l').toArray(), q: [hq.x, hq.y, hq.z, hq.w] });
  }
  return JSON.stringify({ clip: c.clip, rows });
}"""
with sync_playwright() as p:
    b, pg = open_page(p, 'experiments/rpg/tests/animation_sandbox.html' + (f'?who=preset:{preset}' if preset else ''), 600, 400)
    pg.evaluate("() => document.getElementById('pause').click()")
    d = json.loads(pg.evaluate(JS, action)); b.close()
R = d['rows']
sp = [math.dist(R[i + 1]['r'], R[i]['r']) * 30 for i in range(len(R) - 1)]
acc = [abs(sp[i + 1] - sp[i]) for i in range(len(sp) - 1)]
qa = lambda a, b: 2 * math.degrees(math.acos(min(1, abs(sum(x * y for x, y in zip(a, b))))))
hs = [qa(R[i]['q'], R[i + 1]['q']) * 30 for i in range(len(R) - 1)]
print(f"clip {d['clip']}: {len(R)} frames")
print(f"arm-to-head clearance min {min(r['head'] for r in R):.3f} m (frame {min(range(len(R)), key=lambda i: R[i]['head'])})")
print(f"hand-to-torso clearance min R {min(r['tR'] for r in R):.3f}  L {min(r['tL'] for r in R):.3f}")
print(f"right wrist speed change: max {max(acc):.2f} m/s per frame, mean {sum(acc)/len(acc):.2f}  (big max = jerk or loop seam)")
print('right wrist speed m/s:', ' '.join(f'{v:.1f}' for v in sp))
print(f"head turn: mean {sum(hs)/len(hs):.0f} deg/s, max {max(hs):.0f}")
