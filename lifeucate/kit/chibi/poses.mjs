/* lifeucate-rig-v1 poses: pure data and maths (no imports) so the ModelForge preview and the game's chibi.js animator use the exact same poses.
   A pose is { boneName: [rx, ry, rz] } Euler XYZ radians added to the bone's rest rotation. Left and right are mirrored by the helper M().
   Sign conventions (rest A-pose): shoulder z < 0 moves the left arm toward the body (right arm mirrored), elbow x < 0 bends the forearm forward. */
const M = (p) => { const o = {}; for (const [k, v] of Object.entries(p)) { if (/_l$/.test(k)) { o[k] = v; o[k.replace(/_l$/, '_r')] = [v[0], -v[1], -v[2]]; } else o[k] = v; } return o; };
export const POSES = {
  relaxed: M({ shoulder_l: [0.05, 0, -0.2], elbow_l: [-0.28, 0, 0], hand_l: [0, 0, 0.05], thigh_l: [0, 0, -0.02], spine: [0.02, 0, 0], head: [0.03, 0, 0] }),
  pocket: M({ shoulder_l: [0.18, 0, -0.3], elbow_l: [-0.32, 0, -0.1], hand_l: [0.5, 0, 0], head: [0.03, 0, 0], spine: [0.02, 0, 0] }),
  hip: M({ shoulder_l: [-0.05, 0, 0.45], elbow_l: [-0.25, 0, -1.2], hand_l: [0.2, 0, 0.1], head: [0.02, 0, 0] }),
  crossed: { shoulder_l: [-0.98, 0, -0.1], elbow_l: [0, 0, -1.5], hand_l: [0, 0, 0], shoulder_r: [-0.82, 0, 0.1], elbow_r: [0, 0, 1.45], hand_r: [0, 0, 0], head: [0.04, 0, 0] },
  clasp: M({ shoulder_l: [-0.25, 0, -0.35], elbow_l: [-0.7, 0, -0.95], hand_l: [0.1, 0, 0], head: [0.04, 0, 0] }),
};
/* weight shift: a hand-built contrapposto so idle never looks like a mannequin. side = +1 or -1 */
export function stance(side = 1, amt = 1) { const a = amt * side; return { hips: [0, 0.05 * a, 0.035 * a], thigh_l: [0, 0, 0.0], thigh_r: [0.04 * amt, 0, 0], knee_r: [0.08 * amt, 0, 0], spine: [0, -0.04 * a, -0.035 * a], head: [0, 0.06 * a, 0.03 * a] }; }
export function walk(phase, speed = 1) {
  const s = Math.sin(phase * Math.PI * 2), c = Math.cos(phase * Math.PI * 2), k = Math.min(1.3, 0.55 + 0.45 * speed);
  return { thigh_l: [-0.42 * s * k, 0, 0], thigh_r: [0.42 * s * k, 0, 0], knee_l: [0.05 + 0.5 * Math.max(0, c) * k, 0, 0], knee_r: [0.05 + 0.5 * Math.max(0, -c) * k, 0, 0],
    foot_l: [0.15 * Math.max(0, -c), 0, 0], foot_r: [0.15 * Math.max(0, c), 0, 0],
    shoulder_l: [0.4 * s * k, 0, -0.14], shoulder_r: [-0.4 * s * k, 0, 0.14], elbow_l: [-0.35 - 0.15 * Math.max(0, s), 0, 0], elbow_r: [-0.35 - 0.15 * Math.max(0, -s), 0, 0],
    spine: [0.05, 0.1 * s * k, 0.03 * c], head: [0, -0.1 * s * k, -0.03 * c], hips: [0, -0.12 * s * k, 0.025 * s] };
}
/* breathing: tiny chest and head motion, t in seconds */
export function breathe(t) { const b = Math.sin(t * 1.9); return { chest: [0.012 * b, 0, 0], head: [-0.008 * b, 0, 0] }; }
export function wave(t) { const w = Math.sin(t * 9); return { shoulder_r: [0, 0, 2.5], elbow_r: [-0.2, 0.0, 0.5 * w], hand_r: [0, 0, 0.3 * w] }; }
/* merge poses: later ones add to earlier rotations */
export function mix(...ps) { const o = {}; for (const p of ps) for (const [k, v] of Object.entries(p)) { const q = o[k] || [0, 0, 0]; o[k] = [q[0] + v[0], q[1] + v[1], q[2] + v[2]]; } return o; }
/* apply to anything with getObjectByName-style lookup. b(name) returns an object with .rotation.set(x,y,z) and optionally .userData.rest */
export function applyPose(b, pose, w = 1) { for (const [k, v] of Object.entries(pose)) { const o = b(k); if (o) o.rotation.set(v[0] * w, v[1] * w, v[2] * w); } }
