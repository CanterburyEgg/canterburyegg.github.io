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
  { t: 0.00, handY: 0.86, handZ: 0.42, ang: -48, bend: 0.42, drop: 0.07 }, // just after the strike
  { t: 0.16, handY: 1.02, handZ: 0.42, ang: 15, bend: 0.3, drop: 0.05 }, // lift: out in front, clear of the face
  { t: 0.30, handY: 1.42, handZ: 0.40, ang: 95, bend: 0.12, drop: 0.02 },
  { t: 0.42, handY: 1.84, handZ: -0.02, ang: 140, bend: -0.06, drop: 0.0 }, // wound up over the head
  { t: 0.52, handY: 1.88, handZ: -0.06, ang: 155, bend: -0.1, drop: 0.0 },
  { t: 0.66, handY: 1.42, handZ: 0.36, ang: 45, bend: 0.22, drop: 0.04 },
  { t: 0.76, handY: 0.84, handZ: 0.46, ang: -50, bend: 0.48, drop: 0.08 }, // strike
  { t: 0.86, handY: 0.82, handZ: 0.44, ang: -54, bend: 0.46, drop: 0.08 }, // dig in
  { t: 1.00, handY: 0.86, handZ: 0.42, ang: -48, bend: 0.42, drop: 0.07 },
];
export const PICK_SWING = { name: 'Mining_TwoHand', duration: 1.5, strikeAt: 0.76, keys: PICK_KEYS };

const smooth = (u) => u * u * (3 - 2 * u);
function sampleKeys(keys, u) {
  let i = 0;
  while (i < keys.length - 2 && u > keys[i + 1].t) i++;
  const A = keys[i], B = keys[i + 1];
  const k = smooth(Math.min(1, Math.max(0, (u - A.t) / (B.t - A.t))));
  const o = {};
  for (const f of ['handY', 'handZ', 'ang', 'bend', 'drop']) o[f] = A[f] + (B[f] - A[f]) * k;
  return o;
}

// Mirror a world rotation across the character's left-right (x) plane.
const mirrorQ = (q) => new THREE.Quaternion(q.x, -q.y, -q.z, q.w);

// Bake the swing for one character. root: the object the mixer animates; mixer: its mixer;
// base: a library clip for the stance (legs, fingers, head); grip: { pos, rot, slide } the pick's
// grip on the right hand (player_character.js PICK_GRIP); handleOffset: how far down the handle
// (toward its end) the left hand sits from the right.
export function bakeTwoHandSwing({ root, skeleton, mixer, base, grip, swing = PICK_SWING, handleOffset = 0.2, fps = 30 }) {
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
  const C = mirrorQ(worldQuat(B.hand_r)).invert().multiply(worldQuat(B.hand_l));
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
    // right hand: grips the handle partway up; its rotation is set by the grip
    const gripR = V(hipX, k.handY * sc, k.handZ * sc);
    const Hr = F.clone().multiply(gq.clone().invert());
    const handOffR = V(0, 0.08, 0).applyQuaternion(Hr); // palm center sits ~8 cm past the wrist bone
    // elbows point out and down with the hands low, out and forward with them overhead
    const hi = Math.min(1, Math.max(0, (k.handY - 1.0) / 0.8));
    twoBoneIK(B.upperarm_r, B.lowerarm_r, B.hand_r, gripR.clone().sub(handOffR), V(-1, -0.6 + 0.7 * hi, -0.4 + 1.2 * hi));
    setWorldQuat(B.hand_r, Hr);
    // left hand: further down the handle, the mirror of the right hand's grip
    const gripL = gripR.clone().sub(D.clone().multiplyScalar(handleOffset));
    const Hl = mirrorQ(Hr).multiply(C);
    const handOffL = V(0, 0.08, 0).applyQuaternion(Hl);
    twoBoneIK(B.upperarm_l, B.lowerarm_l, B.hand_l, gripL.clone().sub(handOffL), V(1, -0.6 + 0.7 * hi, -0.4 + 1.2 * hi));
    setWorldQuat(B.hand_l, Hl);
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
