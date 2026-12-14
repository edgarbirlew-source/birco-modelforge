/* Rig preview clips for lifeucate-rig-v1: idle, walk and a rig test pose set (arms up, crouch, reach).
   Written as glTF animations (rotation and translation channels on the rig's own bone names), so any viewer plays them.
   Conventions: +y up, +z forward, +x is the character's left. Rotation about +x swings a limb that hangs down toward -z (back);
   so a forward swing is negative. Rotation about +z on the left arm lifts it outward and up (the right arm uses the mirror sign). */
const D = Math.PI / 180;
const qAxis = (ax, deg) => { const h = deg * D / 2, s = Math.sin(h); return [ax[0] * s, ax[1] * s, ax[2] * s, Math.cos(h)]; };
const qMul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const rot = (x = 0, y = 0, z = 0) => qMul(qAxis([0, 0, 1], z), qMul(qAxis([0, 1, 0], y), qAxis([1, 0, 0], x)));
const ease = (t) => t * t * (3 - 2 * t);
/* a clip: { name, duration, loop, tracks: [{ bone, path: 'rotation'|'translation', times, values }] }; translation values are offsets (m) added to the rest */
function sampled(name, duration, n, fn, bones) {
  const times = [], per = {};
  for (let i = 0; i <= n; i++) { const t = duration * i / n; times.push(t); const pose = fn(t / duration); for (const [b, v] of Object.entries(pose)) (per[b] = per[b] || []).push(v); }
  const tracks = [];
  for (const [b, vals] of Object.entries(per)) {
    const isT = vals[0].length === 3 && b.endsWith('@t'); tracks.push({ bone: b.replace('@t', ''), path: isT ? 'translation' : 'rotation', times, values: vals.flat() });
  }
  return { name, duration, tracks };
}
const S = (p) => Math.sin(2 * Math.PI * p);
export function rigClips() {
  const idle = sampled('idle', 2.4, 12, (p) => ({
    chest: rot(-1.2 * S(p), 0, 0), spine: rot(0.8 * S(p), 0, 0), head: rot(1.2 * S(p + 0.15), 2.5 * S(p), 0),
    shoulder_l: rot(0, 0, 1.0 * S(p)), shoulder_r: rot(0, 0, -1.0 * S(p)), 'hips@t': [0, -0.004 * (1 - Math.cos(2 * Math.PI * p)) / 2 * 2, 0],
  }));
  const walk = sampled('walk', 1.0, 16, (p) => {
    const a = S(p), b = S(p + 0.5), kneeL = 38 * Math.max(0, Math.sin(2 * Math.PI * (p - 0.05))), kneeR = 38 * Math.max(0, Math.sin(2 * Math.PI * (p + 0.45)));
    return {
      thigh_l: rot(-26 * a, 0, 0), thigh_r: rot(-26 * b, 0, 0), knee_l: rot(kneeL + 4, 0, 0), knee_r: rot(kneeR + 4, 0, 0),
      foot_l: rot(0.5 * (26 * a - kneeL * 0.4), 0, 0), foot_r: rot(0.5 * (26 * b - kneeR * 0.4), 0, 0),
      shoulder_l: rot(22 * a, 0, 2), shoulder_r: rot(22 * b, 0, -2), elbow_l: rot(-18 - 10 * Math.max(0, a), 0, 0), elbow_r: rot(-18 - 10 * Math.max(0, b), 0, 0),
      spine: rot(3, 5 * a, 0), chest: rot(0, -7 * a, 0), head: rot(0, 3 * a, 0), 'hips@t': [0, -0.018 * Math.abs(S(p)) + 0.004, 0], hips: rot(0, 4 * a, 3 * S(p * 2)),
    };
  });
  const hold = (name, pose) => sampled(name, 2.4, 24, (p) => { const k = p < 0.2 ? ease(p / 0.2) : p < 0.7 ? 1 : p < 0.9 ? ease((0.9 - p) / 0.2) : 0; return pose(k); });
  const id = [0, 0, 0, 1];
  const mix = (q, k) => { const w = k, s = Math.sign(q[3]) || 1; const r = [q[0] * w * s, q[1] * w * s, q[2] * w * s, 1 - w + Math.abs(q[3]) * w]; const n = Math.hypot(...r); return r.map((x) => x / n); };
  const armsUp = hold('arms up', (k) => ({ shoulder_l: mix(rot(0, 0, 172), k), shoulder_r: mix(rot(0, 0, -172), k), elbow_l: mix(rot(0, 0, 0), k), head: mix(rot(-8, 0, 0), k) }));
  const reach = hold('reach', (k) => ({ shoulder_l: mix(rot(-95, 0, 8), k), shoulder_r: mix(rot(-95, 0, -8), k), elbow_l: mix(rot(-10, 0, 0), k), elbow_r: mix(rot(-10, 0, 0), k), spine: mix(rot(10, 0, 0), k), chest: mix(rot(8, 0, 0), k), head: mix(rot(-10, 0, 0), k) }));
  const crouch = hold('crouch', (k) => ({
    thigh_l: mix(rot(-72, 0, 0), k), thigh_r: mix(rot(-72, 0, 0), k), knee_l: mix(rot(112, 0, 0), k), knee_r: mix(rot(112, 0, 0), k), foot_l: mix(rot(-40, 0, 0), k), foot_r: mix(rot(-40, 0, 0), k),
    spine: mix(rot(18, 0, 0), k), chest: mix(rot(10, 0, 0), k), head: mix(rot(-16, 0, 0), k), shoulder_l: mix(rot(-25, 0, 5), k), shoulder_r: mix(rot(-25, 0, -5), k), 'hips@t': [0, -0.148 * k, -0.078 * k],
  }));
  return [idle, walk, armsUp, crouch, reach];
}
