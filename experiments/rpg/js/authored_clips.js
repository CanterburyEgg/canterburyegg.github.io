// =====================================================================
// AUTHORED CLIPS. Our animation library has no two-handed tool swing, so this module builds one
// in code: a base stance is sampled from a library clip, then the spine, legs and both arms are
// posed with two-bone IK so both hands hold the pick's handle through an overhead swing.
// The result is baked into an ordinary AnimationClip (every bone, every frame), per character,
// so it blends in and out like any other clip and fits that character's proportions exactly.
// =====================================================================
import * as THREE from 'three';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const tmpQ = new THREE.Quaternion(), tmpQ2 = new THREE.Quaternion(), tmpV = V(), tmpV2 = V();

function worldPos(b) { return b.getWorldPosition(V()); }
function worldQuat(b) { return b.getWorldQuaternion(new THREE.Quaternion()); }
// Rotate bone b (in world terms) by q, keeping its children attached.
function rotateWorld(b, q) {
  const parentQ = b.parent ? worldQuat(b.parent) : new THREE.Quaternion();
  const wq = worldQuat(b);
  b.quaternion.copy(parentQ.clone().invert().multiply(q.clone().multiply(wq)));
  b.updateMatrixWorld(true);
}
function setWorldQuat(b, wq) {
  const parentQ = b.parent ? worldQuat(b.parent) : new THREE.Quaternion();
  b.quaternion.copy(parentQ.invert().multiply(wq));
  b.updateMatrixWorld(true);
}
// Aim bone a so the direction to `child` points along `dir` instead (shortest rotation).
function aim(a, child, dir) {
  const cur = worldPos(child).sub(worldPos(a)).normalize();
  rotateWorld(a, tmpQ.setFromUnitVectors(cur, dir.clone().normalize()));
}

// Two-bone IK: put `end` at `target`, bending the middle joint toward `pole`.
export function twoBoneIK(upper, mid, end, target, pole) {
  const S = worldPos(upper), E = worldPos(mid), W = worldPos(end);
  const a = S.distanceTo(E), b = E.distanceTo(W);
  const toT = target.clone().sub(S);
  const c = Math.min(Math.max(toT.length(), Math.abs(a - b) + 1e-3), a + b - 1e-3);
  const d = toT.normalize();
  const cosA = (a * a + c * c - b * b) / (2 * a * c);
  const n = pole.clone().sub(d.clone().multiplyScalar(pole.dot(d))).normalize();
  const elbow = S.clone().add(d.clone().multiplyScalar(a * cosA)).add(n.multiplyScalar(a * Math.sqrt(Math.max(0, 1 - cosA * cosA))));
  aim(upper, mid, elbow.clone().sub(S));
  aim(mid, end, target.clone().sub(worldPos(mid)));
}

// ---------------------------------------------------------------------
// The two-handed pick swing. Keys are in the character's own space (+z forward, +y up, hips at
// the origin's x). handY: right hand height, handZ: how far in front; ang: handle angle in degrees
// from straight ahead (90 = up, 180 = back over the head, negative = pointing down); bend: spine
// forward bend (radians); drop: how far the hips sink (knees bend).
// ---------------------------------------------------------------------
const PICK_KEYS = [
  // twist: shoulders turn to the right (radians) as the pick goes up, and back for the strike.
  // bend is relative to the stance clip, which already hunches forward: the negative values in the
  // middle stand the character up so the head is out of the hands' way.
  // The hands stay well out in front until they're above the head (a bent-over head sits right
  // where they'd otherwise pass), and the windup stays where both arms can reach.
  { t: 0.00, handX: 0.0, handY: 0.80, handZ: 0.70, ang: -44, bend: 0.62, drop: 0.09, twist: 0.0 }, // just after the strike
  { t: 0.16, handX: -0.10, handY: 1.08, handZ: 0.72, ang: 25, bend: 0.28, drop: 0.07, twist: 0.1 }, // pull it out, keep it out front
  { t: 0.28, handX: -0.16, handY: 1.44, handZ: 0.60, ang: 95, bend: -0.06, drop: 0.03, twist: 0.25 }, // up past the face, at arm's length
  { t: 0.38, handX: -0.12, handY: 1.80, handZ: 0.26, ang: 150, bend: -0.22, drop: 0.0, twist: 0.35 },
  { t: 0.48, handX: -0.05, handY: 1.86, handZ: -0.06, ang: 172, bend: -0.28, drop: 0.0, twist: 0.38 }, // wound up over the head
  { t: 0.57, handX: -0.12, handY: 1.74, handZ: 0.46, ang: 120, bend: -0.22, drop: 0.01, twist: 0.28 }, // swing starts up and forward
  { t: 0.64, handX: -0.14, handY: 1.45, handZ: 0.70, ang: 50, bend: -0.12, drop: 0.03, twist: 0.12 }, // down the right of the face, the back bends only once the hands are past it
  { t: 0.70, handX: -0.07, handY: 1.08, handZ: 0.74, ang: -5, bend: 0.28, drop: 0.07, twist: 0.02 },
  { t: 0.76, handX: 0.0, handY: 0.80, handZ: 0.72, ang: -44, bend: 0.66, drop: 0.1, twist: 0.0 }, // strike, arms long
  { t: 0.88, handX: 0.0, handY: 0.78, handZ: 0.71, ang: -48, bend: 0.68, drop: 0.11, twist: 0.0 }, // dig in
  { t: 1.00, handX: 0.0, handY: 0.80, handZ: 0.70, ang: -44, bend: 0.62, drop: 0.09, twist: 0.0 },
];
export const PICK_SWING = { name: 'Mining_TwoHand', duration: 1.5, strikeAt: 0.76, keys: PICK_KEYS };

// One smooth curve through all the poses (a looping cubic spline), so the hands keep moving
// through each pose instead of easing to a stop at every one.
const FIELDS = ['handX', 'handY', 'handZ', 'ang', 'bend', 'drop', 'twist'];
function sampleKeys(keys, u) {
  const K = keys.slice(0, -1); // the last key repeats the first: the loop closes on its own
  const n = K.length, at = (i) => K[((i % n) + n) % n], tAt = (i) => K[((i % n) + n) % n].t + Math.floor(i / n);
  let i = 0;
  while (i < n - 1 && u >= K[i + 1].t) i++;
  const t0 = tAt(i), t1 = tAt(i + 1), h = t1 - t0, x = (u - t0) / h;
  const h00 = 2 * x ** 3 - 3 * x ** 2 + 1, h10 = x ** 3 - 2 * x ** 2 + x, h01 = -2 * x ** 3 + 3 * x ** 2, h11 = x ** 3 - x ** 2;
  const o = {};
  for (const f of FIELDS) {
    const slope = (j) => (at(j + 1)[f] - at(j - 1)[f]) / (tAt(j + 1) - tAt(j - 1)); // Catmull-Rom tangent
    o[f] = h00 * at(i)[f] + h10 * h * slope(i) + h01 * at(i + 1)[f] + h11 * h * slope(i + 1);
  }
  return o;
}

// Mirror a world rotation across the character's left-right (x) plane.

// Bake the swing for one character. root: the object the mixer animates; mixer: its mixer;
// base: a library clip for the stance (legs, fingers, head); grip: { pos, rot, slide } the pick's
// grip on the right hand (player_character.js PICK_GRIP); handleOffset: how far down the handle
// (toward its end) the left hand sits from the right.
export function bakeTwoHandSwing({ root, skeleton, mixer, base, grip, swing = PICK_SWING, handleOffset = 0.17, fps = 30 }) {
  const bones = skeleton.bones;
  const B = Object.fromEntries(bones.map((b) => [b.name, b]));
  const need = ['Head', 'neck_01', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'upperarm_r', 'lowerarm_r', 'hand_r', 'upperarm_l', 'lowerarm_l', 'hand_l', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r'];
  if (need.some((n) => !B[n])) return null;
  // the pick's frame relative to the right hand (same math as applyGrip in player_character.js)
  const gq = new THREE.Quaternion().setFromEuler(new THREE.Euler().fromArray(grip.rot));
  const gp = V(...grip.pos).sub(V(0, grip.slide || 0, 0).applyQuaternion(gq));
  // left/right bind relationship, so the left hand can take the mirror of the right hand's grip
  const saved = bones.map((b) => b.quaternion.clone());
  const savedPelvis = B.pelvis.position.clone();
  const savedRoot = { p: root.position.clone(), q: root.quaternion.clone() };
  root.position.set(0, 0, 0); root.quaternion.identity();
  root.updateMatrixWorld(true);
  // fwd: which way the forearm leaves each hand (in the hand's frame)
  const gqInv = gq.clone().invert();
  const HrB = worldQuat(B.hand_r), HlB = worldQuat(B.hand_l);
  // Each hand's anatomy in its own frame: f toward the fingers, a from pinky to index, n out of
  // the palm. The left grip is the right grip re-expressed in the left hand's anatomy, so the
  // handle crosses both palms the same way and both thumbs point up the haft.
  const localPos = (child, hand) => worldPos(child).applyMatrix4(hand.matrixWorld.clone().invert());
  const anatomy = (side) => {
    const hand = B['hand_' + side];
    const f = localPos(B['middle_01_' + side], hand).normalize();
    const a = localPos(B['index_01_' + side], hand).sub(localPos(B['pinky_01_' + side], hand));
    a.sub(f.clone().multiplyScalar(a.dot(f))).normalize();
    const n = f.clone().cross(a);
    if (side === 'l') n.negate(); // mirrored hand: keep n on the palm side for both
    return { f, a, n, len: localPos(B['middle_01_' + side], hand).length() };
  };
  const AR = anatomy('r'), AL = anatomy('l');
  const toAnat = (v, A) => [v.dot(A.f), v.dot(A.a), v.dot(A.n)];
  const fromAnat = (c, A) => A.f.clone().multiplyScalar(c[0]).add(A.a.clone().multiplyScalar(c[1])).add(A.n.clone().multiplyScalar(c[2]));
  const pR = V(0, 0.08, 0);
  const aR = V(0, 1, 0).applyQuaternion(gq);
  const aL = fromAnat(toAnat(aR, AR), AL).normalize();
  const pL = fromAnat(toAnat(pR, AR), AL).multiplyScalar(AL.len / AR.len);
  // the stance clip only curls the right hand around its sword; curl the left the same way
  const fingerNames = ['index', 'middle', 'ring', 'pinky', 'thumb'].flatMap((f) => [1, 2, 3].map((i) => `${f}_0${i}`));
  const fwdR = worldPos(B.lowerarm_r).sub(worldPos(B.hand_r)).applyQuaternion(HrB.clone().invert()).normalize();
  const fwdL = worldPos(B.lowerarm_l).sub(worldPos(B.hand_l)).applyQuaternion(HlB.clone().invert()).normalize();
  let flipR = null, prevL = null, prevSwivel = 0;
  const duckRec = [], headRec = [];
  let duckSmooth = null, headSmooth = null, headGaze = null;
  // average each frame with its neighbours around the loop (triangle weights, +-r frames)
  const smoothLoop = (arr, r, mix) => arr.map((_, i) => {
    const vals = [];
    for (let k = -r; k <= r; k++) vals.push([arr[(((i + k) % arr.length) + arr.length) % arr.length], (r + 1 - Math.abs(k)) / ((r + 1) * (r + 1))]);
    return mix(vals);
  });
  // the head as a ball: from the head bone, a little further along the neck-to-head line
  const HEAD_CLEAR = 0.21; // head radius plus arm thickness
  const headCenter = () => { const h = worldPos(B.Head), nk = worldPos(B.neck_01); return h.clone().add(h.clone().sub(nk).normalize().multiplyScalar(0.12)); };
  const segDist = (p, a, b) => { const ab = b.clone().sub(a), t = Math.max(0, Math.min(1, p.clone().sub(a).dot(ab) / ab.lengthSq())); return p.distanceTo(a.clone().add(ab.multiplyScalar(t))); };
  // how far each palm can reach from its shoulder (upper arm + forearm + a little palm), with slack
  const armLen = (s) => worldPos(B['upperarm_' + s]).distanceTo(worldPos(B['lowerarm_' + s])) + worldPos(B['lowerarm_' + s]).distanceTo(worldPos(B['hand_' + s]));
  const reachR = (armLen('r') + 0.06) * 0.97, reachL = (armLen('l') + 0.06) * 0.97;
  // keys are written for a ~1.45 m standing shoulder height; scale them to this character
  // (measured before the stance clip crouches it)
  const sc = worldPos(B.upperarm_r).y / 1.45;
  const action = mixer.clipAction(base);
  action.reset().setLoop(THREE.LoopRepeat, Infinity).setEffectiveWeight(1).play();

  const n = Math.round(swing.duration * fps);
  const times = [], quats = bones.map(() => []), pelvisPos = [];
  // Two laps: the first only warms up the frame-to-frame choices (grip spin, elbow swing), so the
  // recorded lap ends exactly where it begins and the loop has no seam.
  for (let lap = 0; lap < 2; lap++) for (let f = 0; f <= n; f++) {
    if (lap === 0 && f === n) continue;
    const u = f / n;
    // start each frame from the bind pose: bones the stance clip doesn't animate must not keep
    // last frame's bend
    bones.forEach((b, i) => b.quaternion.copy(saved[i]));
    B.pelvis.position.copy(savedPelvis);
    action.time = (u * swing.duration) % base.duration;
    mixer.update(0);
    root.updateMatrixWorld(true);
    const k = sampleKeys(swing.keys, u);
    // feet stay planted where the stance put them
    const feet = ['l', 'r'].map((s) => ({ s, p: worldPos(B['foot_' + s]), q: worldQuat(B['foot_' + s]) }));
    const hipX = worldPos(B.pelvis).x;
    // hips sink, spine bends forward (and arches back at the top of the swing)
    B.pelvis.position.y -= (k.drop * sc) / (B.pelvis.parent ? B.pelvis.parent.getWorldScale(tmpV).y : 1);
    B.pelvis.updateMatrixWorld(true);
    for (const s of ['spine_01', 'spine_02', 'spine_03']) { B[s].rotateX(k.bend / 3); B[s].updateMatrixWorld(true); }
    // shoulders turn right on the way up (about the vertical); the neck turns back so the eyes stay forward
    const twistQ = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), -k.twist / 3);
    for (const s of ['spine_01', 'spine_02', 'spine_03']) rotateWorld(B[s], twistQ);
    rotateWorld(B.neck_01, new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), k.twist * 0.8));
    if (B.neck_01) { B.neck_01.rotateX(-k.bend * 0.55); B.neck_01.updateMatrixWorld(true); } // keep eyes on the rock, not chin to chest
    for (const ft of feet) {
      twoBoneIK(B['thigh_' + ft.s], B['calf_' + ft.s], B['foot_' + ft.s], ft.p, V(0, 0, 1)); // knees bend forward
      setWorldQuat(B['foot_' + ft.s], ft.q);
    }
    // the pick's frame: handle along D (toward the head), striking side along S
    const a = THREE.MathUtils.degToRad(k.ang);
    const D = V(0, Math.sin(a), Math.cos(a));
    const S = V(0, -Math.cos(a), Math.sin(a));
    const X = D.clone().cross(S);
    const F = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, D, S));
    // right hand: grips the handle partway up. The pick has a prong on each side, so its frame
    // can spin half a turn about the handle; take whichever lets the forearm come from the right.
    const gripR = V(hipX + k.handX * sc, k.handY * sc, k.handZ * sc);
    // never ask an arm for more than it has: pull the grip toward the shoulders until both hands
    // reach (short arms otherwise leave the left hand behind, off the handle)
    const shR = worldPos(B.upperarm_r), shL = worldPos(B.upperarm_l), shMid = shR.clone().add(shL).multiplyScalar(0.5);
    for (let it = 0; it < 16; it++) {
      const gl = gripR.clone().sub(D.clone().multiplyScalar(handleOffset));
      const over = Math.max(gripR.distanceTo(shR) - reachR, gl.distanceTo(shL) - reachL);
      if (over <= 0) break;
      gripR.lerp(shMid, Math.min(0.5, over / Math.max(0.05, gripR.distanceTo(shMid)) + 0.01));
    }
    if (flipR === null) {
      const toShoulder = worldPos(B.upperarm_r).sub(gripR).normalize();
      const score = (q) => fwdR.clone().applyQuaternion(q).dot(toShoulder);
      const q0 = F.clone().multiply(gqInv), q1 = new THREE.Quaternion().setFromAxisAngle(D, Math.PI).multiply(F).multiply(gqInv);
      flipR = score(q1) > score(q0);
    }
    const Fr = flipR ? new THREE.Quaternion().setFromAxisAngle(D, Math.PI).multiply(F) : F;
    const Hr = Fr.clone().multiply(gqInv);
    // elbows point out and down with the hands low, out and forward with them overhead
    const hi = Math.min(1, Math.max(0, (k.handY - 1.0) / 0.8));
    twoBoneIK(B.upperarm_r, B.lowerarm_r, B.hand_r, gripR.clone().sub(pR.clone().applyQuaternion(Hr)), V(-1, -0.6 + 0.6 * hi, -0.3 + 1.1 * hi));
    setWorldQuat(B.hand_r, Hr);
    // left hand: further down the handle, thumb toward the head like the right hand (the mirror of
    // its grip), spun about the handle so the forearm comes from the left shoulder, without a jump
    const gripL = gripR.clone().sub(D.clone().multiplyScalar(handleOffset));
    const baseQ = new THREE.Quaternion().setFromUnitVectors(aL, D);
    const toShoulderL = worldPos(B.upperarm_l).sub(gripL).normalize();
    let best = null, bestS = -Infinity;
    for (let deg = 0; deg < 360; deg += 2) {
      const q = new THREE.Quaternion().setFromAxisAngle(D, THREE.MathUtils.degToRad(deg)).multiply(baseQ);
      let sc2 = fwdL.clone().applyQuaternion(q).dot(toShoulderL);
      if (prevL) sc2 += 1.0 * Math.abs(q.dot(prevL)); // stay close to last frame's grip
      if (sc2 > bestS) { bestS = sc2; best = q; }
    }
    prevL = best;
    // left elbow: swing it around the shoulder-to-wrist line until the whole arm clears the head
    // (overhead, the forearm otherwise cuts through it), staying close to last frame's choice
    const wristL = gripL.clone().sub(pL.clone().applyQuaternion(best));
    const basePole = V(1, -0.6 + 0.3 * hi, -0.3 + 1.2 * hi);
    const axis = wristL.clone().sub(worldPos(B.upperarm_l)).normalize();
    const head = headCenter();
    let pick = null;
    for (let deg = -120; deg <= 120; deg += 5) {
      const pole = basePole.clone().applyAxisAngle(axis, THREE.MathUtils.degToRad(deg));
      twoBoneIK(B.upperarm_l, B.lowerarm_l, B.hand_l, wristL, pole);
      const sh = worldPos(B.upperarm_l), el = worldPos(B.lowerarm_l), wr = worldPos(B.hand_l);
      const clear = Math.min(segDist(head, sh, el), segDist(head, el, wr));
      const cost = Math.max(0, HEAD_CLEAR - clear) * 40 + Math.abs(deg - prevSwivel) * 0.004 + Math.abs(deg) * 0.002;
      if (!pick || cost < pick.cost) pick = { cost, deg, pole };
    }
    prevSwivel = pick.deg;
    twoBoneIK(B.upperarm_l, B.lowerarm_l, B.hand_l, wristL, pick.pole);
    setWorldQuat(B.hand_l, best);
    for (const fn of fingerNames) if (B[fn + '_l'] && B[fn + '_r']) B[fn + '_l'].quaternion.copy(B[fn + '_r'].quaternion); // close the left fist like the right
    // the head ducks: if an arm still passes close, tip the head to the left (and back or down) (the way
    // you'd move your head out of your own swing), as little as it takes
    const armClear = () => { const hc = headCenter(); return Math.min(...[['upperarm_l', 'lowerarm_l'], ['lowerarm_l', 'hand_l'], ['upperarm_r', 'lowerarm_r'], ['lowerarm_r', 'hand_r']].map(([a, b]) => segDist(hc, worldPos(B[a]), worldPos(B[b])))); };
    const neckQ = B.neck_01.quaternion.clone();
    const duckBy = (roll, pitch) => { B.neck_01.quaternion.copy(neckQ); B.neck_01.updateMatrixWorld(true); rotateWorld(B.neck_01, new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch, 0, roll))); };
    if (lap === 0) {
      let duck = { cost: Infinity };
      for (const roll of [0, -0.1, -0.2, -0.3, -0.4, -0.5, -0.6]) for (const pitch of [0, -0.12, -0.24, -0.36, 0.12, 0.24]) { // roll < 0: toward the left shoulder
        duckBy(roll, pitch);
        const cost = Math.max(0, HEAD_CLEAR - armClear()) * 50 + Math.abs(roll) + Math.abs(pitch);
        if (cost < duck.cost) duck = { cost, roll, pitch };
      }
      duckBy(duck.roll, duck.pitch);
      duckRec[f] = [duck.roll, duck.pitch];
      headRec[f] = worldQuat(B.Head);
      continue;
    }
    // recorded lap: the duck and the head's facing, smoothed over the whole loop, so the head moves
    // in one slow, steady arc instead of bobbing frame to frame
    if (!duckSmooth) {
      duckSmooth = smoothLoop(duckRec.map((d) => d.slice()), 6, (vals) => [0, 1].map((j) => vals.reduce((t, [v, w]) => t + v[j] * w, 0)));
      headSmooth = smoothLoop(headRec, 6, (vals) => {
        const q0 = vals[0][0], acc = new THREE.Quaternion(0, 0, 0, 0);
        for (const [q, w] of vals) { const sg = q.dot(q0) < 0 ? -w : w; acc.x += q.x * sg; acc.y += q.y * sg; acc.z += q.z * sg; acc.w += q.w * sg; }
        return acc.normalize();
      });
      headGaze = smoothLoop(headSmooth, Math.floor(n / 2) - 1, (vals) => {
        const q0 = vals[0][0], acc = new THREE.Quaternion(0, 0, 0, 0);
        for (const [q, w] of vals) { const sg = q.dot(q0) < 0 ? -w : w; acc.x += q.x * sg; acc.y += q.y * sg; acc.z += q.z * sg; acc.w += q.w * sg; }
        return acc.normalize();
      })[0];
    }
    // smoothing shaves the duck's peaks, so lean a little further to keep the clearance
    duckBy(...duckSmooth[f % n].map((v) => v * 1.4));
    // the eyes stay on the work: half way between the smoothed facing and one steady gaze
    setWorldQuat(B.Head, headSmooth[f % n].clone().slerp(headGaze, 0.5));
    times.push(u * swing.duration);
    bones.forEach((b, i) => quats[i].push(b.quaternion.x, b.quaternion.y, b.quaternion.z, b.quaternion.w));
    pelvisPos.push(B.pelvis.position.x, B.pelvis.position.y, B.pelvis.position.z);
  }
  action.stop();
  mixer.uncacheAction(base);
  bones.forEach((b, i) => b.quaternion.copy(saved[i]));
  B.pelvis.position.copy(savedPelvis);
  root.position.copy(savedRoot.p); root.quaternion.copy(savedRoot.q);
  root.updateMatrixWorld(true);
  // a light smoothing pass over the upper body (around the loop) irons out frame-to-frame wobble
  // from the per-frame solves; legs are left alone so the feet stay planted
  const legs = /^(thigh|calf|foot|ball)_|^pelvis$|^root$/;
  bones.forEach((b, i) => {
    if (legs.test(b.name)) return;
    let q = quats[i];
    for (let pass = 0; pass < 2; pass++) {
      const out = q.slice(), m = n; // frames 0..n-1 form the loop; frame n repeats frame 0
      for (let f = 0; f < m; f++) {
        const at = (k) => ((k % m) + m) % m;
        const c = [f, at(f - 1), at(f + 1)].map((k) => q.slice(k * 4, k * 4 + 4));
        const acc = [0, 0, 0, 0];
        [[c[0], 0.5], [c[1], 0.25], [c[2], 0.25]].forEach(([v, w]) => {
          const sgn = v[0] * c[0][0] + v[1] * c[0][1] + v[2] * c[0][2] + v[3] * c[0][3] < 0 ? -1 : 1;
          for (let j = 0; j < 4; j++) acc[j] += v[j] * w * sgn;
        });
        const len = Math.hypot(...acc);
        for (let j = 0; j < 4; j++) out[f * 4 + j] = acc[j] / len;
      }
      for (let j = 0; j < 4; j++) out[m * 4 + j] = out[j];
      q = out;
    }
    quats[i] = q;
  });
  const tracks = bones.map((b, i) => new THREE.QuaternionKeyframeTrack(`${b.name}.quaternion`, times, quats[i]));
  tracks.push(new THREE.VectorKeyframeTrack('pelvis.position', times, pelvisPos));
  return new THREE.AnimationClip(swing.name, swing.duration, tracks);
}
