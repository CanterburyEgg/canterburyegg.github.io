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
  { t: 0.00, handX: 0.0, handY: 0.78, handZ: 0.66, ang: -52, bend: 0.66, drop: 0.09 }, // just after the strike
  { t: 0.16, handX: -0.12, handY: 1.00, handZ: 0.62, ang: 10, bend: 0.45, drop: 0.07 }, // pull it out, up the right side
  { t: 0.30, handX: -0.30, handY: 1.42, handZ: 0.40, ang: 95, bend: 0.14, drop: 0.03 },
  { t: 0.42, handX: -0.30, handY: 1.86, handZ: -0.08, ang: 165, bend: -0.08, drop: 0.0 }, // wound up over the right shoulder, clear of the head
  { t: 0.52, handX: -0.28, handY: 1.88, handZ: -0.12, ang: 178, bend: -0.12, drop: 0.0 },
  { t: 0.58, handX: -0.28, handY: 1.80, handZ: 0.36, ang: 115, bend: 0.06, drop: 0.01 }, // swing starts out and forward
  { t: 0.64, handX: -0.15, handY: 1.50, handZ: 0.70, ang: 50, bend: 0.24, drop: 0.03 }, // down through the middle, out in front
  { t: 0.70, handX: -0.06, handY: 1.06, handZ: 0.72, ang: -5, bend: 0.5, drop: 0.07 },
  { t: 0.76, handX: 0.0, handY: 0.78, handZ: 0.68, ang: -52, bend: 0.7, drop: 0.1 }, // strike, arms long
  { t: 0.86, handX: 0.0, handY: 0.75, handZ: 0.66, ang: -56, bend: 0.72, drop: 0.11 }, // dig in
  { t: 1.00, handX: 0.0, handY: 0.78, handZ: 0.66, ang: -52, bend: 0.66, drop: 0.09 },
];
export const PICK_SWING = { name: 'Mining_TwoHand', duration: 1.5, strikeAt: 0.76, keys: PICK_KEYS };

const smooth = (u) => u * u * (3 - 2 * u);
function sampleKeys(keys, u) {
  let i = 0;
  while (i < keys.length - 2 && u > keys[i + 1].t) i++;
  const A = keys[i], B = keys[i + 1];
  const k = smooth(Math.min(1, Math.max(0, (u - A.t) / (B.t - A.t))));
  const o = {};
  for (const f of ['handX', 'handY', 'handZ', 'ang', 'bend', 'drop']) o[f] = A[f] + (B[f] - A[f]) * k;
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
  const need = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'upperarm_r', 'lowerarm_r', 'hand_r', 'upperarm_l', 'lowerarm_l', 'hand_l', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r'];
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
  let flipR = null, prevL = null;
  // how far each palm can reach from its shoulder (upper arm + forearm + a little palm), with slack
  const armLen = (s) => worldPos(B['upperarm_' + s]).distanceTo(worldPos(B['lowerarm_' + s])) + worldPos(B['lowerarm_' + s]).distanceTo(worldPos(B['hand_' + s]));
  const reachR = (armLen('r') + 0.06) * 0.97, reachL = (armLen('l') + 0.06) * 0.97;
  const action = mixer.clipAction(base);
  action.reset().setLoop(THREE.LoopRepeat, Infinity).setEffectiveWeight(1).play();

  // keys are written for a ~1.45 m shoulder height; scale them to this character
  action.time = 0; mixer.update(0); root.updateMatrixWorld(true);
  const sc = worldPos(B.upperarm_r).y / 1.45;
  const n = Math.round(swing.duration * fps);
  const times = [], quats = bones.map(() => []), pelvisPos = [];
  for (let f = 0; f <= n; f++) {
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
    for (let deg = 0; deg < 360; deg += 6) {
      const q = new THREE.Quaternion().setFromAxisAngle(D, THREE.MathUtils.degToRad(deg)).multiply(baseQ);
      let sc2 = fwdL.clone().applyQuaternion(q).dot(toShoulderL);
      if (prevL) sc2 += 0.5 * Math.abs(q.dot(prevL)); // stay close to last frame's grip
      if (sc2 > bestS) { bestS = sc2; best = q; }
    }
    prevL = best;
    twoBoneIK(B.upperarm_l, B.lowerarm_l, B.hand_l, gripL.clone().sub(pL.clone().applyQuaternion(best)), V(1, -0.6 + 0.3 * hi, -0.3 + 1.2 * hi));
    setWorldQuat(B.hand_l, best);
    for (const fn of fingerNames) if (B[fn + '_l'] && B[fn + '_r']) B[fn + '_l'].quaternion.copy(B[fn + '_r'].quaternion); // close the left fist like the right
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
  const tracks = bones.map((b, i) => new THREE.QuaternionKeyframeTrack(`${b.name}.quaternion`, times, quats[i]));
  tracks.push(new THREE.VectorKeyframeTrack('pelvis.position', times, pelvisPos));
  return new THREE.AnimationClip(swing.name, swing.duration, tracks);
}
