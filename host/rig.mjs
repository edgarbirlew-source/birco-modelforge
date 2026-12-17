/* ModelForge "Rig it": one tap makes a model move (Edgar 2026-11-28: "a button on the workbench where I can just press
   that says rig it so that I can make them animated").

   Runs inside the ModelForge server with the Node standard library only: no GPU, no paid service, no photos sent anywhere.
   It never changes the stored file: the corrections store keeps the result as a new version, and version 0 stays the
   original.

   What it does, by model type (chosen from the model's kind and its shape):
     person / character  -> 17-bone humanoid skeleton (same bone names as the Season 1 characters and Cohen v4),
                            skin weights from the shape, clips Idle Walk Run Wave Cheer Point Talk Sit
     four-legged animal  -> spine, neck, head, tail and three bones per leg, clips Idle Walk Run Sit Lay
     vehicle with parts  -> no skeleton: wheels spin on their own axles (front wheels steer), propellers and rotors
                            spin, clips Drive Steer (and Engines on for aircraft)
   Anything else is refused with a plain reason, never guessed.

   Joints sit at rest with no rotation, so every clip is a set of rotations about the model's own left, up and forward
   directions. Skin weights are a smooth function of position (nearest bone segments, limited by body region, then
   smoothed over the mesh), so touching pieces bend together. */
import { readGLB, writeGLB, sha, EditError } from './edit-engine.mjs';

const FPS = 30;
export const isRigRequest = t => /^\s*(please\s+)?(auto[\s-]?)?rig\b|^\s*(make|turn)\s+(it|this|him|her|them)\s+(animated|move|moving)\b|^\s*animate\s+(it|this|him|her|them)\b/i.test(String(t || ''));
export const wantsFlip = t => /\b(flip(ped)?|swap(ped)?|other end|backwards?|turn(ed)? round|turn(ed)? around|wrong (end|way)|faces? the other)\b/i.test(String(t || ''));
const VEHICLE_KINDS = /^(vehicle|bike|roller|aircraft|boat|hovercraft|frame)$/i;
const PERSON_KINDS = /^(character|avatar|person|human)$/i;
const ANIMAL_KINDS = /^(creature|animal)$/i;
const SPIN = /(^|[_\s.-])(wheel|tyre|tire|prop|propeller|rotor|fan)(s)?($|[_\s.\d-]|[A-Z])/i;
const NOT_SPIN = /(well|arch|liner|steering|spare|flare|cover|guard|house|housing|trim|seam|nacelle)/i;

/* ---------- small vector and quaternion maths (glTF quaternions are [x, y, z, w]) ---------- */
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mulS = (a, s) => [a[0] * s, a[1] * s, a[2] * s], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = a => Math.hypot(a[0], a[1], a[2]), norm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const lerp = (a, b, t) => add(a, mulS(sub(b, a), t));
const RAD = Math.PI / 180, Q0 = [0, 0, 0, 1];
const qaa = (ax, deg) => { const h = deg * RAD / 2, s = Math.sin(h), n = norm(ax); return [n[0] * s, n[1] * s, n[2] * s, Math.cos(h)]; };
function qmul(a, b) { const [ax, ay, az, aw] = a, [bx, by, bz, bw] = b; return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]; }
const qinv = q => [-q[0], -q[1], -q[2], q[3]];
function qrot(q, v) { const p = qmul(qmul(q, [v[0], v[1], v[2], 0]), qinv(q)); return [p[0], p[1], p[2]]; }
function qfrom(u, v) { // shortest rotation taking direction u to direction v
  u = norm(u); v = norm(v); const d = dot(u, v);
  if (d < -0.999999) { let ax = cross([1, 0, 0], u); if (len(ax) < 1e-6) ax = cross([0, 1, 0], u); return qaa(ax, 180); }
  const c = cross(u, v), q = [c[0], c[1], c[2], 1 + d], l = Math.hypot(...q); return q.map(x => x / l);
}
const qn = q => { const l = Math.hypot(...q) || 1; return q.map(x => x / l); };
const ss = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
const pct = (arr, p) => { if (!arr.length) return NaN; const s = Float64Array.from(arr).sort(); return s[Math.min(s.length - 1, Math.max(0, Math.round(p * (s.length - 1))))]; };
const mean = arr => arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : NaN;

/* ---------- the model in its own frame: a = toward its left, y = up from the ground, f = toward its front ---------- */
function frameOf(fwd, c) { const U = [0, 1, 0], F = norm(fwd), L = cross(U, F); return { U, F, L, c }; }
const toW = (fr, a, y, f) => add(add(add(fr.c, mulS(fr.L, a)), mulS(fr.U, y)), mulS(fr.F, f));
function local(P, fr) { // P: Float64Array xyz -> {A, Y, Fz}
  const n = P.length / 3, A = new Float64Array(n), Y = new Float64Array(n), Fz = new Float64Array(n);
  for (let i = 0; i < n; i++) { const x = P[i * 3] - fr.c[0], y = P[i * 3 + 1] - fr.c[1], z = P[i * 3 + 2] - fr.c[2]; A[i] = x * fr.L[0] + y * fr.L[1] + z * fr.L[2]; Y[i] = y; Fz[i] = x * fr.F[0] + y * fr.F[1] + z * fr.F[2]; }
  return { A, Y, Fz, n };
}
function allPoints(doc, max = 1e9, withSkinned = false) {
  const parts = doc.parts.filter(p => withSkinned || !p.skinned), tot = parts.reduce((s, p) => s + p.prims.reduce((t, q) => t + q.pos.length / 3, 0), 0);
  const step = Math.max(1, Math.ceil(tot / max)), out = [];
  for (const p of parts) for (const q of p.prims) for (let i = 0; i < q.pos.length / 3; i += step) out.push(q.pos[i * 3], q.pos[i * 3 + 1], q.pos[i * 3 + 2]);
  return Float64Array.from(out);
}
function boxOf(P) { const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity]; for (let i = 0; i < P.length; i += 3) for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], P[i + c]); mx[c] = Math.max(mx[c], P[i + c]); } return { mn, mx, size: mx.map((v, c) => v - mn[c]), center: mx.map((v, c) => (v + mn[c]) / 2) }; }
/* the a-values in one height band, split into groups wherever there is an empty gap wider than `gap` */
function groups(vals, gap) {
  const s = Float64Array.from(vals).sort(), out = []; if (!s.length) return out;
  let lo = s[0], prev = s[0], n = 1, sum = s[0];
  for (let i = 1; i < s.length; i++) { if (s[i] - prev > gap) { out.push({ lo, hi: prev, n, c: sum / n }); lo = s[i]; n = 0; sum = 0; } n++; sum += s[i]; prev = s[i]; }
  out.push({ lo, hi: prev, n, c: sum / n }); return out;
}

/* ================================================================== humanoid */
const HUMAN = ['hips', 'spine', 'chest', 'neck', 'head', 'upperarm.L', 'forearm.L', 'hand.L', 'upperarm.R', 'forearm.R', 'hand.R', 'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R'];
const HPAR = { spine: 'hips', chest: 'spine', neck: 'chest', head: 'neck' };
for (const s of 'LR') Object.assign(HPAR, { ['upperarm.' + s]: 'chest', ['forearm.' + s]: 'upperarm.' + s, ['hand.' + s]: 'forearm.' + s, ['thigh.' + s]: 'hips', ['shin.' + s]: 'thigh.' + s, ['foot.' + s]: 'shin.' + s });

function humanFrame(P, box, flip) {
  const H = box.size[1], y0 = box.mn[1], cx = box.center[0], cz = box.center[2];
  // the side-to-side direction is the wider one across the shoulders and arms
  const xs = [], zs = []; for (let i = 0; i < P.length; i += 3) { const y = P[i + 1] - y0; if (y > .6 * H && y < .85 * H) { xs.push(P[i]); zs.push(P[i + 2]); } }
  const wx = pct(xs, .98) - pct(xs, .02), wz = pct(zs, .98) - pct(zs, .02), lateralX = wx >= wz;
  let F = lateralX ? [0, 0, 1] : [1, 0, 0];
  // toes point forward: the lowest slice reaches further forward than the shins
  const fr0 = frameOf(F, [cx, y0, cz]), { Y, Fz } = local(P, fr0); const feet = [], shins = [];
  for (let i = 0; i < Y.length; i++) { if (Y[i] < .025 * H) feet.push(Fz[i]); else if (Y[i] > .07 * H && Y[i] < .14 * H) shins.push(Fz[i]); }
  let facing = 'as the model was built (+Z)', d = mean(feet) - mean(shins);
  if (feet.length > 20 && shins.length > 20 && Math.abs(d) > .004 * H) { if (d < 0) F = mulS(F, -1); facing = 'from the feet'; }
  if (flip) { F = mulS(F, -1); facing += ', turned round on request'; }
  return { fr: frameOf(F, [cx, y0, cz]), facing, ambiguous: Math.max(wx, wz) < 1.12 * Math.min(wx, wz) };
}

function humanSkeleton(doc, P, box, flip) {
  const { fr, facing } = humanFrame(P, box, flip), H = box.size[1];
  const { A, Y, Fz, n } = local(P, fr);
  const band = (lo, hi) => { const ix = []; for (let i = 0; i < n; i++) if (Y[i] >= lo && Y[i] < hi) ix.push(i); return ix; };
  const rc = pct(band(.45 * H, .75 * H).map(i => A[i]), .5) || 0;
  const gap = .012 * H, notes = [];
  // crotch: scanning down, the first height where the middle of the body is empty
  let crotch = null;
  for (let y = .62 * H; y > .2 * H; y -= .01 * H) {
    const ix = band(y - .01 * H, y), g = groups(ix.map(i => A[i] - rc), gap * .8);
    const mid = g.find(x => x.lo <= 0 && x.hi >= 0);
    if (ix.length > 30 && !mid && g.some(x => x.c < 0) && g.some(x => x.c > 0)) { crotch = y; break; }
  }
  if (crotch == null) { crotch = .47 * H; notes.push('The legs are joined (a long coat, robe or dress), so the legs bend the cloth as one piece.'); }
  // torso half-width (the group around the middle line) at a height
  const coreAt = y => { const ix = band(y - .015 * H, y + .015 * H), g = groups(ix.map(i => A[i] - rc), gap); const m = g.find(x => x.lo <= 0 && x.hi >= 0) || g.sort((a, b) => Math.abs(a.c) - Math.abs(b.c))[0]; return m ? Math.max(-m.lo, m.hi) : .1 * H; };
  // neck: the narrowest middle part between the chest and the top of the head
  let neckY = .84 * H, best = Infinity;
  for (let y = crotch + .36 * (H - crotch); y < .95 * H; y += .01 * H) { const w = coreAt(y); if (w < best * .999) { best = w; neckY = y; } }
  const shY = neckY - .1 * (neckY - crotch), chestY = neckY - .3 * (neckY - crotch);
  const chestHW = coreAt(chestY), shA = Math.max(.07 * H, Math.min(.14 * H, chestHW * .85));
  const midF = (y, w = .015 * H, half = chestHW * .6) => { const ix = band(y - w, y + w).filter(i => Math.abs(A[i] - rc) < half); return ix.length ? mean(ix.map(i => Fz[i])) : 0; };
  // which points are arms: outside the body's middle group in a height band, or (above the waist) wider than the chest
  const waistY = crotch + .4 * (shY - crotch), region = new Int8Array(n); // 0 body, 1 left arm, 2 right arm, 3 left leg, 4 right leg
  const step = .02 * H;
  for (let y = shY + .06 * H; y > .05 * H; y -= step) {
    const ix = band(y - step, y); if (!ix.length) continue;
    const g = groups(ix.map(i => A[i] - rc), gap); if (g.length < 2) continue;
    let core;
    if (y > crotch) core = [g.find(x => x.lo <= 0 && x.hi >= 0) || g.slice().sort((a, b) => Math.abs(a.c) - Math.abs(b.c))[0]];
    else { const l = g.filter(x => x.c >= 0).sort((a, b) => a.c - b.c)[0], r = g.filter(x => x.c < 0).sort((a, b) => b.c - a.c)[0]; core = [l, r].filter(Boolean); }
    const lo = Math.min(...core.map(x => x.lo)), hi = Math.max(...core.map(x => x.hi));
    for (const i of ix) { const a = A[i] - rc; if (a > hi + 1e-9) region[i] = 1; else if (a < lo - 1e-9) region[i] = 2; }
  }
  // arms clear of the body between the waist and the armpit? (if not, big arm moves would stretch the clothes)
  const clear = {}; for (const [s, rg] of [['L', 1], ['R', 2]]) { let c = 0; for (let i = 0; i < n; i++) if (region[i] === rg && Y[i] > waistY && Y[i] < shY - .04 * H) c++; clear[s] = c > .002 * n; }
  for (let i = 0; i < n; i++) if (!region[i] && Y[i] > waistY && Y[i] < shY + .08 * H && Math.abs(A[i] - rc) > chestHW * 1.08) region[i] = A[i] > rc ? 1 : 2;
  for (let i = 0; i < n; i++) if (!region[i] && Y[i] < crotch) region[i] = A[i] > rc ? 3 : 4;
  const J = {};
  const P3 = i => toW(fr, A[i], Y[i], Fz[i]);
  // spine
  const hipY = crotch + .08 * (H - crotch);
  const spineAt = y => toW(fr, rc, y, midF(y));
  J.hips = spineAt(hipY); J.spine = spineAt(hipY + .33 * (shY - hipY)); J.chest = spineAt(hipY + .7 * (shY - hipY));
  J.neck = spineAt((shY + neckY) / 2); J.head = spineAt(neckY + .08 * (H - neckY)); J._top = toW(fr, rc, H, midF(H - .05 * H, .05 * H));
  // arms
  const armLen = 1.3 * (shY - crotch);
  for (const [s, rg, sg] of [['L', 1, 1], ['R', 2, -1]]) {
    const S = toW(fr, rc + sg * shA, shY, midF(shY)), pts = []; for (let i = 0; i < n; i++) if (region[i] === rg) pts.push(i);
    let T, free = pts.length > .003 * n;
    if (free) {
      const d = pts.map(i => len(sub(P3(i), S))), cut = pct(d, .985), far = pts.filter((_, k) => d[k] >= cut);
      T = [0, 1, 2].map(c => mean(far.map(i => P3(i)[c])));
      if (len(sub(T, S)) < .45 * armLen) free = false;
    }
    if (!free) { T = add(S, mulS(norm(add(mulS(fr.U, -1), mulS(fr.L, sg * .12))), armLen)); notes.push(`The ${s === 'L' ? 'left' : 'right'} arm is not clear of the body, so its bones follow a standard arm length; hands touching the sides may pull the clothes.`); }
    const at = t => { const B = lerp(S, T, t), ax = norm(sub(T, S)), L0 = len(sub(T, S)), near = free ? pts.filter(i => Math.abs(dot(sub(P3(i), S), ax) / L0 - t) < .04) : []; return near.length > 12 ? [0, 1, 2].map(c => mean(near.map(i => P3(i)[c]))) : B; };
    J['upperarm.' + s] = S; J['forearm.' + s] = at(.43); J['hand.' + s] = at(.77); J['_tip.' + s] = T;
    if (!pts.length) for (let i = 0; i < n; i++) if (Y[i] > crotch && Y[i] < shY && Math.abs(A[i] - rc) > chestHW * .95 && Math.sign(A[i] - rc) === sg) region[i] = rg;
  }
  // legs
  for (const [s, rg] of [['L', 3], ['R', 4]]) {
    const leg = []; for (let i = 0; i < n; i++) if (region[i] === rg) leg.push(i);
    const cen = (lo, hi) => { const ix = leg.filter(i => Y[i] >= lo && Y[i] < hi); return ix.length > 8 ? [0, 1, 2].map(c => mean(ix.map(i => P3(i)[c]))) : null; };
    const top = cen(crotch - .08 * H, crotch - .01 * H) || toW(fr, rc + (s === 'L' ? 1 : -1) * .08 * H, crotch - .04 * H, midF(crotch));
    const ta = dot(sub(top, fr.c), fr.L), tf = dot(sub(top, fr.c), fr.F);
    J['thigh.' + s] = toW(fr, ta, hipY, tf);
    const kneeY = .58 * crotch, ankY = .09 * crotch;
    J['shin.' + s] = cen(kneeY - .02 * H, kneeY + .02 * H) || toW(fr, ta, kneeY, tf);
    J['foot.' + s] = cen(ankY - .01 * H, ankY + .015 * H) || toW(fr, ta, ankY, tf);
    const foot = leg.filter(i => Y[i] < ankY), fz = foot.map(i => Fz[i]), toeF = foot.length ? pct(fz, .97) : tf + .1 * H;
    const toeA = foot.length ? mean(foot.map(i => A[i])) : ta;
    J['_toe.' + s] = toW(fr, toeA, .3 * ankY, toeF);
  }
  const seg = { hips: ['hips', 'spine'], spine: ['spine', 'chest'], chest: ['chest', 'neck'], neck: ['neck', 'head'], head: ['head', '_top'] };
  for (const s of 'LR') Object.assign(seg, { ['upperarm.' + s]: ['upperarm.' + s, 'forearm.' + s], ['forearm.' + s]: ['forearm.' + s, 'hand.' + s], ['hand.' + s]: ['hand.' + s, '_tip.' + s],
    ['thigh.' + s]: ['thigh.' + s, 'shin.' + s], ['shin.' + s]: ['shin.' + s, 'foot.' + s], ['foot.' + s]: ['foot.' + s, '_toe.' + s] });
  const allowed = (a, y, side) => { // body region -> bones it may follow
    const s = side > 0 ? 'L' : 'R', list = ['hips', 'spine', 'chest', 'neck', 'head'];
    if (y > shY - .1 * H) list.push('upperarm.' + s); if (y < crotch + .12 * H) list.push('thigh.' + s); return list;
  };
  const regionOf = p => { // the region of any vertex (the same rules, from its position)
    const a = dot(sub(p, fr.c), fr.L), y = dot(sub(p, fr.c), fr.U), f = dot(sub(p, fr.c), fr.F), side = a >= rc ? 1 : -1;
    return { a, y, f, side };
  };
  const stiff = !clear.L || !clear.R; if (stiff) notes.push('The arms are joined to the body down the sides (common on photo builds), so arm moves are kept small to avoid stretching the clothes.');
  return { kind: 'humanoid', stiff, fr, H, J, bones: HUMAN, parent: HPAR, seg, allowed, regionOf, region, P, notes, facing,
    rc, crotch, shY, chestHW, extra: { crotch: +(crotch / H).toFixed(3), neck: +(neckY / H).toFixed(3), shoulders: +(shY / H).toFixed(3) } };
}

/* ================================================================== four-legged */
const LEGS = ['FL', 'FR', 'RL', 'RR'];
function quadSkeleton(doc, P, box, flip, legs = 0) {
  const H = box.size[1], y0 = box.mn[1], lateralZ = box.size[0] >= box.size[2], notes = [];
  let F = lateralZ ? [1, 0, 0] : [0, 0, 1];
  const fr0 = frameOf(F, [box.center[0], y0, box.center[2]]);
  let { A, Y, Fz, n } = local(P, fr0);
  // the head end is the taller end (head and neck, or shoulder hump); the model's own front is used when they tie
  const fmin = pct(Fz, .002), fmax = pct(Fz, .998), Lg = fmax - fmin;
  const endH = (lo, hi) => pct(Array.from(Y).filter((_, i) => Fz[i] >= lo && Fz[i] < hi), .95);
  const front = endH(fmax - .3 * Lg, fmax + 1), back = endH(fmin - 1, fmin + .3 * Lg);
  let facing = 'from the taller end (head)';
  if (back > front * 1.03) F = mulS(F, -1); else if (Math.abs(back - front) < .03 * H) facing = 'as the model was built (both ends the same height)';
  if (flip) { F = mulS(F, -1); facing += ', turned round on request'; }
  const fr = frameOf(F, [box.center[0], y0, box.center[2]]); ({ A, Y, Fz, n } = local(P, fr));
  const f0 = pct(Fz, .002), f1 = pct(Fz, .998), L = f1 - f0, rc = pct(A, .5);
  // legs reach the ground: slices along the body whose lowest points touch the floor
  const NB = 48, low = new Array(NB).fill(null), top = new Array(NB).fill(null), bins = Array.from({ length: NB }, () => []);
  for (let i = 0; i < n; i++) { const b = Math.min(NB - 1, Math.max(0, Math.floor((Fz[i] - f0) / L * NB))); bins[b].push(i); }
  bins.forEach((ix, b) => { if (ix.length > 10) { low[b] = pct(ix.map(i => Y[i]), .02); top[b] = pct(ix.map(i => Y[i]), .97); } });
  const legBin = low.map(v => v != null && v < .1 * H), runs = []; let cur = null;
  legBin.forEach((v, b) => { if (v) { if (!cur) runs.push(cur = [b, b]); else cur[1] = b; } else cur = null; });
  if (!runs.length) return { refuse: 'I could not find legs that reach the ground, so this does not look like a standing four-legged animal.' };
  // legs in a stride touch the ground in several places: split front from back at the widest stretch of belly
  let rear = runs[0], frontRun = runs[runs.length - 1];
  if (runs.length > 2) { let gi = 0, gw = -1; for (let i = 0; i + 1 < runs.length; i++) { const g = runs[i + 1][0] - runs[i][1]; if (g > gw) { gw = g; gi = i; } }
    rear = [runs[0][0], runs[gi][1]]; frontRun = [runs[gi + 1][0], runs[runs.length - 1][1]]; }
  if (legs === 2) { const a = runs[0][0], b = runs[runs.length - 1][1]; notes.push('Two-legged on request (legs=2): the feet are in a stride.'); return bipedSkeleton(fr, P, H, facing, notes, [a, b], { A, Y, Fz, n, f0, f1, L, rc, NB, low }); }
  if (runs.length === 1) { const [a, b] = runs[0]; if (b - a < 6) return bipedSkeleton(fr, P, H, facing, notes, runs[0], { A, Y, Fz, n, f0, f1, L, rc, NB, low }); rear = [a, a + Math.floor((b - a) * .3)]; frontRun = [b - Math.floor((b - a) * .3), b]; notes.push('The front and back legs overlap from the side, so the leg split is estimated.'); }
  const binF = b => f0 + (b + .5) / NB * L;
  const between = []; for (let b = rear[1] + 1; b < frontRun[0]; b++) if (low[b] != null) between.push(low[b]);
  const belly = between.length ? pct(between, .5) : .45 * H;
  const zone = { F: [binF(frontRun[0]) - .02 * L, binF(frontRun[1]) + .02 * L], R: [binF(rear[0]) - .02 * L, binF(rear[1]) + .02 * L] };
  const region = new Int8Array(n); // 0 body, 1..4 legs FL FR RL RR, 5 head and neck, 6 tail
  for (let i = 0; i < n; i++) {
    if (Y[i] < belly + .04 * H) { for (const [k, z] of [['F', zone.F], ['R', zone.R]]) if (Fz[i] >= z[0] - .04 * L && Fz[i] <= z[1] + .04 * L) region[i] = (k === 'F' ? 1 : 3) + (A[i] >= rc ? 0 : 1); }
  }
  const P3 = i => toW(fr, A[i], Y[i], Fz[i]), J = {}, cen = ix => [0, 1, 2].map(c => mean(ix.map(i => P3(i)[c])));
  const backAt = (lo, hi) => { const ix = []; for (let i = 0; i < n; i++) if (Fz[i] >= lo && Fz[i] < hi && Y[i] > belly) ix.push(i); return ix; };
  const midY = (lo, hi) => { const ix = backAt(lo, hi); return ix.length ? (belly + pct(ix.map(i => Y[i]), .95)) / 2 : (belly + H) / 2; };
  const fF = (zone.F[0] + zone.F[1]) / 2, fR = (zone.R[0] + zone.R[1]) / 2;
  J.hips = toW(fr, rc, midY(fR - .05 * L, fR + .05 * L), fR); J.chest = toW(fr, rc, midY(fF - .05 * L, fF + .05 * L), fF);
  // head and neck: everything in front of the front legs; the head is the front-most tenth
  const ahead = []; for (let i = 0; i < n; i++) if (Fz[i] > zone.F[1] + .02 * L && Y[i] > belly * .7) ahead.push(i);
  const tip = ahead.filter(i => Fz[i] > f1 - .1 * L);
  const neckBase = toW(fr, rc, midY(zone.F[1], zone.F[1] + .06 * L) + .1 * (H - belly), zone.F[1] + .03 * L);
  const headC = tip.length > 10 ? cen(tip) : toW(fr, rc, .8 * H, f1 - .05 * L);
  J.neck = neckBase; J.head = lerp(neckBase, headC, .62); J._nose = toW(fr, dot(sub(headC, fr.c), fr.L), dot(sub(headC, fr.c), fr.U), f1);
  for (let i = 0; i < n; i++) if (!region[i] && Fz[i] > zone.F[1] + .02 * L) region[i] = 5;
  // tail: what sticks out behind the rump
  const rumpF = zone.R[0] - .03 * L, behind = []; for (let i = 0; i < n; i++) if (Fz[i] < rumpF - .04 * L && Y[i] > belly * .5) behind.push(i);
  const tailLen = rumpF - f0;
  if (behind.length > .002 * n && tailLen > .06 * L) {
    const end = behind.filter(i => Fz[i] < f0 + .03 * L), tail0 = toW(fr, rc, midY(rumpF - .03 * L, rumpF + .03 * L) + .15 * (H - belly) * .5, rumpF);
    const tailTip = end.length > 4 ? cen(end) : toW(fr, rc, belly, f0);
    J.tail1 = tail0; J.tail2 = lerp(tail0, tailTip, .5); J._tailtip = tailTip;
    for (let i = 0; i < n; i++) if (!region[i] && Fz[i] < rumpF - .02 * L) region[i] = 6;
  }
  // legs: top joint inside the body, then knee (or hock) and ankle from the leg's own points
  for (const [k, rg] of [['FL', 1], ['FR', 2], ['RL', 3], ['RR', 4]]) {
    const leg = []; for (let i = 0; i < n; i++) if (region[i] === rg) leg.push(i);
    if (leg.length < 20) return { refuse: `I could not find the ${({ FL: 'front left', FR: 'front right', RL: 'back left', RR: 'back right' })[k]} leg.` };
    const at = (lo, hi) => { const ix = leg.filter(i => Y[i] >= lo && Y[i] < hi); return ix.length > 6 ? cen(ix) : null; };
    const up = at(belly - .08 * H, belly + .02 * H) || cen(leg), body = k[0] === 'F' ? J.chest : J.hips;
    const ua = dot(sub(up, fr.c), fr.L), uf = dot(sub(up, fr.c), fr.F), by = dot(sub(body, fr.c), fr.U);
    J['leg' + k] = toW(fr, rc + (ua - rc) * .85, (belly + by) / 2, uf);
    const kneeY = belly * (k[0] === 'F' ? .5 : .42), ankY = belly * .13;
    J['leg' + k + '_knee'] = at(kneeY - .03 * H, kneeY + .03 * H) || toW(fr, ua, kneeY, uf);
    J['leg' + k + '_ankle'] = at(ankY - .02 * H, ankY + .02 * H) || toW(fr, ua, ankY, uf);
    const foot = leg.filter(i => Y[i] < ankY);
    J['_toe' + k] = foot.length ? toW(fr, mean(foot.map(i => A[i])), 0, pct(foot.map(i => Fz[i]), .95)) : toW(fr, ua, 0, uf + .03 * L);
  }
  const bones = ['hips', 'chest', 'neck', 'head', ...(J.tail1 ? ['tail1', 'tail2'] : []), ...LEGS.flatMap(k => ['leg' + k, 'leg' + k + '_knee', 'leg' + k + '_ankle'])];
  const parent = { chest: 'hips', neck: 'chest', head: 'neck', tail1: 'hips', tail2: 'tail1' };
  for (const k of LEGS) Object.assign(parent, { ['leg' + k]: k[0] === 'F' ? 'chest' : 'hips', ['leg' + k + '_knee']: 'leg' + k, ['leg' + k + '_ankle']: 'leg' + k + '_knee' });
  const seg = { hips: ['hips', 'chest'], chest: ['chest', 'neck'], neck: ['neck', 'head'], head: ['head', '_nose'], ...(J.tail1 ? { tail1: ['tail1', 'tail2'], tail2: ['tail2', '_tailtip'] } : {}) };
  for (const k of LEGS) Object.assign(seg, { ['leg' + k]: ['leg' + k, 'leg' + k + '_knee'], ['leg' + k + '_knee']: ['leg' + k + '_knee', 'leg' + k + '_ankle'], ['leg' + k + '_ankle']: ['leg' + k + '_ankle', '_toe' + k] });
  const regionOf = p => ({ a: dot(sub(p, fr.c), fr.L), y: dot(sub(p, fr.c), fr.U), f: dot(sub(p, fr.c), fr.F) });
  return { kind: 'quadruped', fr, H, L, J, bones, parent, seg, region, regionOf, P, notes, facing, rc, belly, zone, rumpF, tail: !!J.tail1,
    extra: { length_m: +L.toFixed(3), belly: +(belly / H).toFixed(3) } };
}

/* Two-legged animal with a level body (T-rex, raptor, big birds walking): one pair of legs under the hips, the body
   reaching forward to the neck and head and back into the tail. Same bone names as the four-legged rig, back legs only. */
function bipedSkeleton(fr, P, H, facing, notes, run, d) {
  const { A, Y, Fz, n, f0, f1, L, rc, NB, low } = d, binF = b => f0 + (b + .5) / NB * L;
  if (L < 1.1 * H) return { refuse: 'I found one pair of legs and the body is not long and level, so this looks like an animal standing upright. Upright animals are not supported yet.' };
  const zR = [binF(run[0]) - .03 * L, binF(run[1]) + .03 * L], fR = (zR[0] + zR[1]) / 2;
  // belly: the lowest body point just in front of and behind the legs
  const near = []; for (let b = 0; b < NB; b++) { const f = binF(b); if (low[b] != null && Math.abs(f - fR) > .08 * L && Math.abs(f - fR) < .22 * L) near.push(low[b]); }
  const belly = near.length ? Math.min(.75 * H, pct(near, .5)) : .5 * H;
  const region = new Int8Array(n);
  for (let i = 0; i < n; i++) if (Y[i] < belly + .03 * H && Fz[i] >= zR[0] - .05 * L && Fz[i] <= zR[1] + .05 * L) region[i] = A[i] >= rc ? 3 : 4;
  const P3 = i => toW(fr, A[i], Y[i], Fz[i]), J = {}, cen = ix => [0, 1, 2].map(c => mean(ix.map(i => P3(i)[c])));
  const midY = (lo, hi) => { const ix = []; for (let i = 0; i < n; i++) if (Fz[i] >= lo && Fz[i] < hi && Y[i] > belly) ix.push(Y[i]); return ix.length ? (belly + pct(ix, .95)) / 2 : (belly + H) / 2; };
  const ahead = f1 - fR, fC = fR + .38 * ahead, fN = fR + .62 * ahead;
  J.hips = toW(fr, rc, midY(fR - .04 * L, fR + .04 * L), fR);
  J.chest = toW(fr, rc, midY(fC - .03 * L, fC + .03 * L), fC);
  J.neck = toW(fr, rc, midY(fN - .03 * L, fN + .03 * L), fN);
  const tip = []; for (let i = 0; i < n; i++) if (Fz[i] > f1 - .08 * L) tip.push(i);
  const headC = tip.length > 10 ? cen(tip) : toW(fr, rc, .8 * H, f1 - .04 * L);
  J.head = lerp(J.neck, headC, .55); J._nose = toW(fr, dot(sub(headC, fr.c), fr.L), dot(sub(headC, fr.c), fr.U), f1);
  for (let i = 0; i < n; i++) if (!region[i] && Fz[i] > fN - .03 * L) region[i] = 5;
  const rumpF = zR[0] - .02 * L, tailLen = rumpF - f0;
  if (tailLen > .08 * L) {
    const end = []; for (let i = 0; i < n; i++) if (Fz[i] < f0 + .03 * L) end.push(i);
    J.tail1 = toW(fr, rc, midY(rumpF - .03 * L, rumpF + .03 * L), rumpF);
    const tailTip = end.length > 4 ? cen(end) : toW(fr, rc, belly, f0);
    J.tail2 = lerp(J.tail1, tailTip, .45); J.tail3 = lerp(J.tail1, tailTip, .75); J._tailtip = tailTip;
    for (let i = 0; i < n; i++) if (!region[i] && Fz[i] < rumpF - .02 * L) region[i] = 6;
  }
  for (const [k, rg] of [['RL', 3], ['RR', 4]]) {
    const leg = []; for (let i = 0; i < n; i++) if (region[i] === rg) leg.push(i);
    if (leg.length < 20) return { refuse: `I could not find the ${k === 'RL' ? 'left' : 'right'} leg.` };
    const at = (lo, hi) => { const ix = leg.filter(i => Y[i] >= lo && Y[i] < hi); return ix.length > 6 ? cen(ix) : null; };
    const up = at(belly - .08 * H, belly + .02 * H) || cen(leg), ua = dot(sub(up, fr.c), fr.L), uf = dot(sub(up, fr.c), fr.F), by = dot(sub(J.hips, fr.c), fr.U);
    J['leg' + k] = toW(fr, rc + (ua - rc) * .8, (belly + by) / 2, uf);
    const kneeY = belly * .52, ankY = belly * .16;
    J['leg' + k + '_knee'] = at(kneeY - .03 * H, kneeY + .03 * H) || toW(fr, ua, kneeY, uf);
    J['leg' + k + '_ankle'] = at(ankY - .02 * H, ankY + .02 * H) || toW(fr, ua, ankY, uf);
    const foot = leg.filter(i => Y[i] < ankY);
    J['_toe' + k] = foot.length ? toW(fr, mean(foot.map(i => A[i])), 0, pct(foot.map(i => Fz[i]), .95)) : toW(fr, ua, 0, uf + .04 * L);
  }
  const tails = J.tail1 ? ['tail1', 'tail2', 'tail3'] : [], legs = ['RL', 'RR'];
  const bones = ['hips', 'chest', 'neck', 'head', ...tails, ...legs.flatMap(k => ['leg' + k, 'leg' + k + '_knee', 'leg' + k + '_ankle'])];
  const parent = { chest: 'hips', neck: 'chest', head: 'neck', tail1: 'hips', tail2: 'tail1', tail3: 'tail2' };
  for (const k of legs) Object.assign(parent, { ['leg' + k]: 'hips', ['leg' + k + '_knee']: 'leg' + k, ['leg' + k + '_ankle']: 'leg' + k + '_knee' });
  const seg = { hips: ['hips', 'chest'], chest: ['chest', 'neck'], neck: ['neck', 'head'], head: ['head', '_nose'], ...(J.tail1 ? { tail1: ['tail1', 'tail2'], tail2: ['tail2', 'tail3'], tail3: ['tail3', '_tailtip'] } : {}) };
  for (const k of legs) Object.assign(seg, { ['leg' + k]: ['leg' + k, 'leg' + k + '_knee'], ['leg' + k + '_knee']: ['leg' + k + '_knee', 'leg' + k + '_ankle'], ['leg' + k + '_ankle']: ['leg' + k + '_ankle', '_toe' + k] });
  const regionOf = p => ({ a: dot(sub(p, fr.c), fr.L), y: dot(sub(p, fr.c), fr.U), f: dot(sub(p, fr.c), fr.F) });
  return { kind: 'biped', fr, H, L, J, bones, parent, seg, region, regionOf, P, notes, facing, rc, belly, zone: { F: [Infinity, Infinity], R: zR }, rumpF, tail: !!J.tail1,
    extra: { length_m: +L.toFixed(3), belly: +(belly / H).toFixed(3), legs: 2 } };
}

/* ================================================================== winged (pterosaurs, big birds, bats, dragons) */
/* Wings spread wider than the animal is long. Body along the front-back line, wings as three-bone chains out to each
   tip, hind legs when they reach the ground. Clips: Idle and Walk on the ground, Flap and Glide in the air. */
function flyerSkeleton(P, box, flip) {
  const H = box.size[1], y0 = box.mn[1], span = box.size[0], notes = [];
  let F = [0, 0, 1];
  let fr = frameOf(F, [box.center[0], y0, box.center[2]]); let { A, Y, Fz, n } = local(P, fr);
  const rc = pct(A, .5), half = Math.max(.08 * span, .12 * box.size[2]);
  const isBody = i => Math.abs(A[i] - rc) < half;
  let bodyIx = []; for (let i = 0; i < n; i++) if (isBody(i)) bodyIx.push(i);
  const bf = bodyIx.map(i => Fz[i]), bmin = pct(bf, .002), bmax = pct(bf, .998), bl = bmax - bmin;
  const endH = (lo, hi) => pct(bodyIx.filter(i => Fz[i] >= lo && Fz[i] < hi).map(i => Y[i]), .95);
  let facing = 'from the taller end (head)';
  if (endH(bmin - 1, bmin + .3 * bl) > endH(bmax - .3 * bl, bmax + 1) * 1.03) F = [0, 0, -1];
  if (flip) { F = mulS(F, -1); facing += ', turned round on request'; }
  fr = frameOf(F, [box.center[0], y0, box.center[2]]); ({ A, Y, Fz, n } = local(P, fr));
  const rc2 = pct(A, .5), body = i => Math.abs(A[i] - rc2) < half;
  bodyIx = []; for (let i = 0; i < n; i++) if (body(i)) bodyIx.push(i);
  const f0 = pct(bodyIx.map(i => Fz[i]), .002), f1 = pct(bodyIx.map(i => Fz[i]), .998), L = f1 - f0;
  const P3 = i => toW(fr, A[i], Y[i], Fz[i]), J = {}, cen = ix => [0, 1, 2].map(c => mean(ix.map(i => P3(i)[c])));
  const region = new Int8Array(n); // 0 body, 3/4 legs, 5 head and neck, 6 tail, 7/8 wings left/right
  // wings: everything out past the body, with the shoulder where the wing meets it
  const wingAt = (s, a0, a1) => { const ix = []; for (let i = 0; i < n; i++) { const d = (A[i] - rc2) * s; if (d >= a0 && d < a1) ix.push(i); } return ix; };
  const sh = {}, wf = [];
  for (const [s, k] of [[1, 'L'], [-1, 'R']]) {
    const root = wingAt(s, half, half + .06 * span), tip = wingAt(s, .45 * span, span);
    if (root.length < 20 || tip.length < 5) return { refuse: 'I could not find both wings.' };
    const rc3 = cen(root), at = f => { const ix = wingAt(s, f * span - .03 * span, f * span + .03 * span); return ix.length > 5 ? cen(ix) : null; };
    J['wing' + k + '1'] = rc3; J['wing' + k + '2'] = at(.2) || lerp(rc3, cen(tip), .4); J['wing' + k + '3'] = at(.34) || lerp(rc3, cen(tip), .7); J['_wingtip' + k] = cen(tip);
    sh[k] = rc3; wf.push(dot(sub(rc3, fr.c), fr.F));
    for (let i = 0; i < n; i++) if ((A[i] - rc2) * s >= half * .9 && (Y[i] > .15 * H || (A[i] - rc2) * s > 2 * half)) region[i] = k === 'L' ? 7 : 8; // toes spread wide stay with the legs
  }
  const fW = mean(wf);
  // legs: body points that reach the ground
  const legsIx = bodyIx.filter(i => Y[i] < .08 * H && !region[i]);
  let fR = fW - .15 * L, belly = .35 * H, hasLegs = legsIx.length > 30;
  if (hasLegs) {
    fR = pct(legsIx.map(i => Fz[i]), .5);
    const near = bodyIx.filter(i => Math.abs(Fz[i] - fR) > .1 * L && Math.abs(Fz[i] - fR) < .3 * L && !region[i]).map(i => Y[i]);
    // belly: lowest body point beside the legs, or a third of the way up
    belly = Math.max(.12 * H, Math.min(.6 * H, near.length ? pct(near, .05) : .35 * H));
    for (const i of bodyIx) if (!region[i] && Y[i] < belly && Math.abs(Fz[i] - fR) < .2 * L) region[i] = A[i] >= rc2 ? 3 : 4;
  } else notes.push('No legs reach the ground, so this flyer has no walking legs.');
  const midY = (lo, hi) => { const ys = bodyIx.filter(i => Fz[i] >= lo && Fz[i] < hi && Y[i] > belly).map(i => Y[i]); return ys.length ? (pct(ys, .05) + pct(ys, .95)) / 2 : (belly + H) / 2; };
  J.hips = toW(fr, rc2, midY(fR - .05 * L, fR + .05 * L), fR);
  J.chest = toW(fr, rc2, midY(fW - .05 * L, fW + .05 * L), Math.max(fW, fR + .1 * L));
  const cf = dot(sub(J.chest, fr.c), fr.F), fN = cf + .3 * (f1 - cf);
  J.neck = toW(fr, rc2, midY(fN - .04 * L, fN + .04 * L), fN);
  const tipIx = bodyIx.filter(i => Fz[i] > f1 - .12 * L), headC = tipIx.length > 10 ? cen(tipIx) : toW(fr, rc2, .8 * H, f1 - .05 * L);
  J.head = lerp(J.neck, headC, .5); J._nose = toW(fr, dot(sub(headC, fr.c), fr.L), dot(sub(headC, fr.c), fr.U), f1);
  for (const i of bodyIx) if (!region[i] && Fz[i] > fN - .04 * L) region[i] = 5;
  const rumpF = fR - .08 * L, tailLen = rumpF - f0;
  if (tailLen > .1 * L) {
    const end = bodyIx.filter(i => Fz[i] < f0 + .04 * L);
    J.tail1 = toW(fr, rc2, midY(rumpF - .03 * L, rumpF + .03 * L), rumpF); const tt = end.length > 4 ? cen(end) : toW(fr, rc2, belly, f0);
    J.tail2 = lerp(J.tail1, tt, .5); J._tailtip = tt;
    for (const i of bodyIx) if (!region[i] && Fz[i] < rumpF - .02 * L) region[i] = 6;
  }
  const legs = hasLegs ? ['RL', 'RR'] : [];
  for (const [k, rg] of [['RL', 3], ['RR', 4]].filter(([k]) => legs.includes(k))) {
    const leg = bodyIx.filter(i => region[i] === rg);
    if (leg.length < 20) return { refuse: `I could not find the ${k === 'RL' ? 'left' : 'right'} leg.` };
    const at = (lo, hi) => { const ix = leg.filter(i => Y[i] >= lo && Y[i] < hi); return ix.length > 6 ? cen(ix) : null; };
    const up = at(belly - .06 * H, belly + .02 * H) || cen(leg), ua = dot(sub(up, fr.c), fr.L), uf = dot(sub(up, fr.c), fr.F);
    J['leg' + k] = toW(fr, rc2 + (ua - rc2) * .8, belly, uf);
    const kneeY = belly * .55, ankY = belly * .18;
    J['leg' + k + '_knee'] = at(kneeY - .03 * H, kneeY + .03 * H) || toW(fr, ua, kneeY, uf);
    J['leg' + k + '_ankle'] = at(ankY - .02 * H, ankY + .02 * H) || toW(fr, ua, ankY, uf);
    const foot = leg.filter(i => Y[i] < ankY);
    J['_toe' + k] = foot.length ? toW(fr, mean(foot.map(i => A[i])), 0, pct(foot.map(i => Fz[i]), .95)) : toW(fr, ua, 0, uf + .04 * L);
  }
  const tails = J.tail1 ? ['tail1', 'tail2'] : [], wings = ['L', 'R'].flatMap(k => ['wing' + k + '1', 'wing' + k + '2', 'wing' + k + '3']);
  const bones = ['hips', 'chest', 'neck', 'head', ...tails, ...wings, ...legs.flatMap(k => ['leg' + k, 'leg' + k + '_knee', 'leg' + k + '_ankle'])];
  const parent = { chest: 'hips', neck: 'chest', head: 'neck', tail1: 'hips', tail2: 'tail1' };
  const seg = { hips: ['hips', 'chest'], chest: ['chest', 'neck'], neck: ['neck', 'head'], head: ['head', '_nose'], ...(J.tail1 ? { tail1: ['tail1', 'tail2'], tail2: ['tail2', '_tailtip'] } : {}) };
  for (const k of ['L', 'R']) { Object.assign(parent, { ['wing' + k + '1']: 'chest', ['wing' + k + '2']: 'wing' + k + '1', ['wing' + k + '3']: 'wing' + k + '2' });
    Object.assign(seg, { ['wing' + k + '1']: ['wing' + k + '1', 'wing' + k + '2'], ['wing' + k + '2']: ['wing' + k + '2', 'wing' + k + '3'], ['wing' + k + '3']: ['wing' + k + '3', '_wingtip' + k] }); }
  for (const k of legs) { Object.assign(parent, { ['leg' + k]: 'hips', ['leg' + k + '_knee']: 'leg' + k, ['leg' + k + '_ankle']: 'leg' + k + '_knee' });
    Object.assign(seg, { ['leg' + k]: ['leg' + k, 'leg' + k + '_knee'], ['leg' + k + '_knee']: ['leg' + k + '_knee', 'leg' + k + '_ankle'], ['leg' + k + '_ankle']: ['leg' + k + '_ankle', '_toe' + k] }); }
  const regionOf = p => ({ a: dot(sub(p, fr.c), fr.L), y: dot(sub(p, fr.c), fr.U), f: dot(sub(p, fr.c), fr.F) });
  return { kind: 'flyer', fr, H, L, J, bones, parent, seg, region, regionOf, P, notes, facing, rc: rc2, belly, zone: { F: [Infinity, Infinity], R: [fR - .1 * L, fR + .1 * L] }, rumpF, tail: !!J.tail1, legs: hasLegs,
    extra: { length_m: +L.toFixed(3), span_m: +span.toFixed(3), legs: legs.length } };
}
/* ground: stand and walk with the wings folded up and back; air: wingbeats and a soaring glide (lifted to flying height) */
function flyerClips(sk) {
  const { fr, H, J } = sk, Lt = fr.L, U = fr.U, F = fr.F;
  const body = (G, pitch = 0, roll = 0, yaw = 0) => { G.hips = qmul(qaa(U, yaw), qmul(qaa(F, roll), qaa(Lt, pitch))); G.chest = G.hips; };
  const neck = (G, nod, turn) => { G.neck = qmul(G.chest, qmul(qaa(U, turn * .5), qaa(Lt, nod * .5))); G.head = qmul(G.neck, qmul(qaa(U, turn * .5), qaa(Lt, nod * .5))); };
  const tail = (G, sway, lift) => { if (!sk.tail) return; G.tail1 = qmul(G.hips, qmul(qaa(U, sway), qaa(Lt, lift))); G.tail2 = qmul(G.tail1, qmul(qaa(U, sway), qaa(Lt, lift))); };
  // one wing: raise (+ up), sweep (+ back), then the outer bones bend further by `bend` (down) and fold back by `fold`
  const wing = (G, k, raise, sweep, bend = 0, fold = 0) => { const s = k === 'L' ? 1 : -1;
    G['wing' + k + '1'] = qmul(G.chest, qmul(qaa(U, s * sweep), qaa(F, s * raise)));
    G['wing' + k + '2'] = qmul(G['wing' + k + '1'], qmul(qaa(U, s * fold * .5), qaa(F, -s * bend * .5)));
    G['wing' + k + '3'] = qmul(G['wing' + k + '2'], qmul(qaa(U, s * fold * .5), qaa(F, -s * bend * .5))); };
  const leg = (G, k, top, mid, low) => { if (!sk.legs) return; G['leg' + k] = qmul(G.hips, qaa(Lt, top)); G['leg' + k + '_knee'] = qmul(G['leg' + k], qaa(Lt, -mid)); G['leg' + k + '_ankle'] = qmul(G['leg' + k + '_knee'], qaa(Lt, low)); };
  const tuck = G => { leg(G, 'RL', -60, 90, 40); leg(G, 'RR', -60, 90, 40); };
  const air = .9 * H;
  return {
    Idle: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; body(G, .8 * s); neck(G, 4 * s, 14 * Math.sin(2 * Math.PI * t + 1)); tail(G, 4 * s, 0);
      for (const k of 'LR') wing(G, k, 22 + 2 * s, 50, -14, 75); leg(G, 'RL', 0, 0, 0); leg(G, 'RR', 0, 0, 0); return { G, plant: sk.legs, off: mulS(U, .004 * H * s) }; }],
    Walk: [1.2, t => { const G = {}, s = Math.sin(2 * Math.PI * t); body(G, 0, 3 * s, 4 * s); neck(G, 4 * Math.sin(4 * Math.PI * t), -6 * s); tail(G, -6 * s, 0);
      for (const k of 'LR') wing(G, k, 22 + 3 * (k === 'L' ? s : -s), 50, -14, 75);
      for (const [k, ph] of [['RL', 0], ['RR', .5]]) { const u = 2 * Math.PI * (t + ph), up = Math.max(0, Math.cos(u)) ** 1.3; leg(G, k, -20 * Math.sin(u), 35 * up, 25 * up); }
      return { G, plant: sk.legs, off: mulS(U, -.01 * H * Math.cos(4 * Math.PI * t)) }; }],
    Flap: [.9, t => { const u = 2 * Math.PI * t, s = Math.sin(u), G = {}; body(G, -4 + 3 * Math.cos(u)); neck(G, 6, 0); tail(G, 0, 4); tuck(G);
      // downstroke straight and strong, upstroke with the outer wing bent back
      for (const k of 'LR') wing(G, k, 38 * s, 0, s < 0 ? 0 : 25 * s, s < 0 ? 0 : 20 * s);
      return { G, plant: false, off: mulS(U, air + .05 * H * Math.cos(u)) }; }],
    Glide: [4, t => { const u = 2 * Math.PI * t, s = Math.sin(u), G = {}; body(G, -2, 8 * s, 4 * s); neck(G, 4, 10 * s); tail(G, 3 * s, 2); tuck(G);
      for (const k of 'LR') wing(G, k, 6 + (k === 'L' ? 3 : -3) * s, 0, -4, 0);
      return { G, plant: false, off: mulS(U, air + .03 * H * s) }; }],
  };
}

/* walk on two legs: hips bob, body and tail counter-swing, head stays steady */
function bipedClips(sk) {
  const { fr, H, J } = sk, Lt = fr.L, U = fr.U;
  const body = (G, pitch = 0, roll = 0, yaw = 0) => { G.hips = qmul(qaa(U, yaw), qmul(qaa(fr.F, roll), qaa(Lt, pitch))); G.chest = qmul(G.hips, qaa(Lt, pitch * -.3)); };
  const neck = (G, nod, turn) => { G.neck = qmul(G.chest, qmul(qaa(U, turn * .5), qaa(Lt, nod * .5))); G.head = qmul(G.neck, qmul(qaa(U, turn * .5), qaa(Lt, nod * .5))); };
  const tail = (G, sway, lift) => { if (!sk.tail) return; G.tail1 = qmul(G.hips, qmul(qaa(U, sway), qaa(Lt, lift))); G.tail2 = qmul(G.tail1, qmul(qaa(U, sway * 1.2), qaa(Lt, lift * .6))); G.tail3 = qmul(G.tail2, qmul(qaa(U, sway * 1.4), qaa(Lt, lift * .4))); };
  const leg = (G, k, top, mid, low) => { G['leg' + k] = qmul(G.hips, qaa(Lt, top)); G['leg' + k + '_knee'] = qmul(G['leg' + k], qaa(Lt, -mid)); G['leg' + k + '_ankle'] = qmul(G['leg' + k + '_knee'], qaa(Lt, low)); };
  const stride = (G, t, swing, lift) => { for (const [k, ph] of [['RL', 0], ['RR', .5]]) { const u = 2 * Math.PI * (t + ph), s = Math.sin(u), up = Math.max(0, Math.cos(u)) ** 1.3; leg(G, k, -swing * s, lift * up, .7 * lift * up); } };
  const legLen = len(sub(J.legRL, J.legRL_ankle));
  return {
    Idle: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; body(G, .8 * s); neck(G, 4 * s, 12 * Math.sin(2 * Math.PI * t + 1)); tail(G, 8 * s, 0); for (const k of ['RL', 'RR']) leg(G, k, 0, 0, 0); return { G, plant: true, off: mulS(U, .004 * H * s) }; }],
    Walk: [1.4, t => { const G = {}, s = Math.sin(2 * Math.PI * t); body(G, 0, 3 * s, 4 * s); neck(G, 3 * Math.sin(4 * Math.PI * t), -6 * s); tail(G, -10 * s, 0);
      stride(G, t, 22, 38); return { G, plant: true, off: mulS(U, -.012 * H * Math.cos(4 * Math.PI * t)) }; }],
    Run: [.75, t => { const G = {}, s = Math.sin(2 * Math.PI * t); body(G, 6 + 3 * Math.sin(4 * Math.PI * t), 2 * s, 3 * s); neck(G, -10, -4 * s); tail(G, -8 * s, -6);
      stride(G, t, 38, 70); return { G, plant: true, lift: .05 * H * Math.max(0, Math.sin(4 * Math.PI * t)) }; }],
    Sit: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; body(G, -6); neck(G, 14 + 2 * s, 10 * Math.sin(2 * Math.PI * t + 1)); tail(G, 3 * s, 8);
      for (const k of ['RL', 'RR']) leg(G, k, -55, 125, 75); return { G, plant: true }; }],
    Lay: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; body(G, 0); neck(G, 6 + s, 8 * Math.sin(2 * Math.PI * t + 1)); tail(G, 5 * s, 6);
      for (const k of ['RL', 'RR']) leg(G, k, -70, 150, 85); return { G, plant: false, off: mulS(U, -sk.belly * .9) }; }],
  };
}

/* ---------- skin weights ---------- */
function segDist(p, a, b) { const ab = sub(b, a), t = Math.min(1, Math.max(0, dot(sub(p, a), ab) / (dot(ab, ab) || 1))); return len(sub(p, add(a, mulS(ab, t)))); }
/* allowed bones for one vertex, from the region rules of its skeleton */
function bonesFor(sk, p, nearRegion) {
  if (sk.kind === 'humanoid') {
    const r = sk.regionOf(p), s = r.side > 0 ? 'L' : 'R';
    if (nearRegion === 1 || nearRegion === 2) { const t = nearRegion === 1 ? 'L' : 'R'; return ['chest', 'upperarm.' + t, 'forearm.' + t, 'hand.' + t]; }
    if (nearRegion === 3 || nearRegion === 4) { const t = nearRegion === 3 ? 'L' : 'R'; return ['hips', 'thigh.' + t, 'shin.' + t, 'foot.' + t]; }
    return sk.allowed(r.a, r.y, r.side);
  }
  const k = LEGS[nearRegion - 1];
  if (nearRegion >= 1 && nearRegion <= 4) return [k[0] === 'F' ? 'chest' : 'hips', 'leg' + k, 'leg' + k + '_knee', 'leg' + k + '_ankle'];
  if (nearRegion === 7 || nearRegion === 8) { const k = nearRegion === 7 ? 'L' : 'R'; return ['chest', 'wing' + k + '1', 'wing' + k + '2', 'wing' + k + '3']; }
  if (sk.kind === 'flyer' && (nearRegion === 3 || nearRegion === 4)) { const k = nearRegion === 3 ? 'RL' : 'RR'; return ['hips', 'leg' + k, 'leg' + k + '_knee', 'leg' + k + '_ankle']; }
  if (nearRegion === 5) return ['chest', 'neck', 'head'];
  if (nearRegion === 6) return ['hips', 'tail1', 'tail2'];
  const r = sk.regionOf(p), list = ['hips', 'chest', 'neck'];
  if (sk.tail && r.f < sk.zone.R[0]) list.push('tail1');
  if (sk.kind === 'flyer') { if (sk.legs && r.y < sk.belly + .1 * sk.H && Math.abs(r.f - (sk.zone.R[0] + sk.zone.R[1]) / 2) < .15 * sk.L) list.push(r.a >= sk.rc ? 'legRL' : 'legRR'); return list; }
  if (r.y < sk.belly + .25 * (sk.H - sk.belly)) { const side = r.a >= sk.rc ? 0 : 1; if (Math.abs(r.f - (sk.zone.F[0] + sk.zone.F[1]) / 2) < .12 * sk.L) list.push('leg' + LEGS[side]); if (Math.abs(r.f - (sk.zone.R[0] + sk.zone.R[1]) / 2) < .12 * sk.L) list.push('leg' + LEGS[2 + side]); }
  return list;
}
function gridIndex(P, cell) { const G = new Map(); for (let i = 0; i < P.length / 3; i++) { const k = Math.floor(P[i * 3] / cell) + ',' + Math.floor(P[i * 3 + 1] / cell) + ',' + Math.floor(P[i * 3 + 2] / cell); let a = G.get(k); if (!a) G.set(k, a = []); a.push(i); } return G; }
function nearestRegion(sk, G, cell, p) {
  const cx = Math.floor(p[0] / cell), cy = Math.floor(p[1] / cell), cz = Math.floor(p[2] / cell); let best = -1, bd = Infinity;
  for (let r = 0; r <= 2 && best < 0; r++) for (let dx = -r; dx <= r; dx++) for (let dy = -r; dy <= r; dy++) for (let dz = -r; dz <= r; dz++) {
    if (Math.max(Math.abs(dx), Math.abs(dy), Math.abs(dz)) !== r) continue;
    const a = G.get((cx + dx) + ',' + (cy + dy) + ',' + (cz + dz)); if (!a) continue;
    for (const i of a) { const d = (sk.P[i * 3] - p[0]) ** 2 + (sk.P[i * 3 + 1] - p[1]) ** 2 + (sk.P[i * 3 + 2] - p[2]) ** 2; if (d < bd) { bd = d; best = i; } }
  }
  return best < 0 ? 0 : sk.region[best];
}
function primWeights(sk, prim, G, cell) {
  const nv = prim.pos.length / 3, B = sk.bones.length, bi = Object.fromEntries(sk.bones.map((b, i) => [b, i]));
  const W = new Float32Array(nv * B), eps = (sk.kind === 'humanoid' ? .015 : .02) * sk.H;
  const segs = sk.bones.map(b => [sk.J[sk.seg[b][0]], sk.J[sk.seg[b][1]]]);
  // welded neighbours: points at the same place share weights, then a few smoothing passes over the surface
  const ids = new Map(), map = new Uint32Array(nv); let nw = 0;
  for (let i = 0; i < nv; i++) { const k = prim.pos[i * 3].toFixed(5) + ',' + prim.pos[i * 3 + 1].toFixed(5) + ',' + prim.pos[i * 3 + 2].toFixed(5); let v = ids.get(k); if (v === undefined) { v = nw++; ids.set(k, v); } map[i] = v; }
  const first = new Int32Array(nw).fill(-1); for (let i = 0; i < nv; i++) if (first[map[i]] < 0) first[map[i]] = i;
  const Ww = new Float32Array(nw * B);
  for (let w = 0; w < nw; w++) {
    const i = first[w], p = [prim.pos[i * 3], prim.pos[i * 3 + 1], prim.pos[i * 3 + 2]], allow = bonesFor(sk, p, nearestRegion(sk, G, cell, p));
    let tot = 0; for (const b of allow) { const j = bi[b]; if (j == null) continue; const d = segDist(p, segs[j][0], segs[j][1]), x = 1 / ((d * d + eps * eps) ** 2); Ww[w * B + j] = x; tot += x; }
    for (let j = 0; j < B; j++) Ww[w * B + j] /= tot || 1;
  }
  // neighbour lists from the triangles
  const deg = new Uint32Array(nw), T = prim.idx; for (let t = 0; t < T.length; t += 3) for (let e = 0; e < 3; e++) { deg[map[T[t + e]]] += 2; }
  const off = new Uint32Array(nw + 1); for (let w = 0; w < nw; w++) off[w + 1] = off[w] + deg[w];
  const nb = new Uint32Array(off[nw]), fill = off.slice(0, nw);
  for (let t = 0; t < T.length; t += 3) { const a = map[T[t]], b = map[T[t + 1]], c = map[T[t + 2]]; nb[fill[a]++] = b; nb[fill[a]++] = c; nb[fill[b]++] = a; nb[fill[b]++] = c; nb[fill[c]++] = a; nb[fill[c]++] = b; }
  let cur = Ww, nxt = new Float32Array(nw * B);
  for (let it = 0; it < 6; it++) {
    for (let w = 0; w < nw; w++) { const k = off[w + 1] - off[w]; for (let j = 0; j < B; j++) { let s = 0; for (let q = off[w]; q < off[w + 1]; q++) s += cur[nb[q] * B + j]; nxt[w * B + j] = k ? .5 * cur[w * B + j] + .5 * s / k : cur[w * B + j]; } }
    [cur, nxt] = [nxt, cur];
  }
  const joints = new Uint8Array(nv * 4), weights = new Float32Array(nv * 4);
  for (let i = 0; i < nv; i++) {
    // the jaw bone moves only what the mouth pass marked (_JAW): its bone runs hinge -> snout tip, so by distance alone it
    // took the front of the upper beak/nose with it and opened a hole there (Edgar 2026-11-29 05:07Z, Triceratops beak)
    const w = map[i], row = Array.from({ length: B }, (_, j) => [j === bi.jaw ? 0 : cur[w * B + j], j]).sort((a, b) => b[0] - a[0]).slice(0, 4);
    const s = row.reduce((t, r) => t + r[0], 0) || 1;
    for (let k = 0; k < 4; k++) { joints[i * 4 + k] = row[k][1]; weights[i * 4 + k] = row[k][0] / s; }
    const jw = prim.jaw ? Math.min(1, Math.max(0, prim.jaw[i])) : 0;
    if (jw > 0 && bi.jaw != null) { // mouth: the jaw takes its share, the head side keeps the rest (top three)
      const keep = [0, 1, 2].map(k => [weights[i * 4 + k] * (1 - jw), joints[i * 4 + k]]).filter(r => r[1] !== bi.jaw);
      const row2 = [[jw, bi.jaw], ...keep].slice(0, 4); while (row2.length < 4) row2.push([0, 0]); const s2 = row2.reduce((t, r) => t + r[0], 0) || 1;
      for (let k = 0; k < 4; k++) { joints[i * 4 + k] = row2[k][1]; weights[i * 4 + k] = row2[k][0] / s2; }
    }
    // weights stored as float: make the four add to exactly 1 in 32-bit, as the glTF rules ask
    const sum = weights[i * 4] + weights[i * 4 + 1] + weights[i * 4 + 2]; weights[i * 4 + 3] = Math.max(0, 1 - sum);
  }
  return { joints, weights };
}

/* ---------- clips: each frame gives a world rotation per joint (relative to rest) and a root offset ---------- */
function humanClips(sk, extended = false) {
  const { fr, J, H } = sk, Lt = fr.L, U = fr.U, F = fr.F, down = mulS(U, -1);
  const armRest = s => norm(sub(J['hand.' + s], J['upperarm.' + s])), sideS = s => s === 'L' ? 1 : -1;
  const aim = (out, fwd, s) => { const o = out * RAD, w = fwd * RAD; return norm(add(add(mulS(U, -Math.cos(o) * Math.cos(w)), mulS(Lt, sideS(s) * Math.sin(o))), mulS(F, Math.cos(o) * Math.sin(w) + (out > 90 ? 0 : 0)))); };
  const hinge = {}; for (const s of 'LR') hinge[s] = qrot(qinv(qfrom(armRest(s), aim(8, 0, s))), Lt);
  const arm = (G, s, out, fwd, elbow, extra = Q0) => { if (sk.stiff) { out = Math.min(out, 30); fwd = Math.max(-25, Math.min(fwd, 35)); } G['upperarm.' + s] = qmul(extra, qfrom(armRest(s), aim(out, fwd, s))); G['forearm.' + s] = qmul(G['upperarm.' + s], qaa(hinge[s], -elbow)); G['hand.' + s] = G['forearm.' + s]; };
  const legs = (G, s, thigh, knee, foot = 0) => { G['thigh.' + s] = qmul(G.hips, qaa(Lt, thigh)); G['shin.' + s] = qmul(G['thigh.' + s], qaa(Lt, knee)); G['foot.' + s] = qmul(G['shin.' + s], qaa(Lt, foot)); };
  const spine = (G, yaw, lean, chestYaw = 0, side = 0) => { G.hips = qmul(qaa(U, yaw), qaa(Lt, lean * .3)); G.spine = qmul(G.hips, qaa(Lt, lean * .35)); G.chest = qmul(qmul(G.spine, qaa(U, chestYaw)), qmul(qaa(F, side), qaa(Lt, lean * .35))); G.neck = G.chest; G.head = G.chest; };
  const head = (G, nod, turn) => { G.neck = qmul(G.chest, qmul(qaa(U, turn * .4), qaa(Lt, nod * .4))); G.head = qmul(G.neck, qmul(qaa(U, turn * .6), qaa(Lt, nod * .6))); };
  const thighLen = len(sub(J['shin.L'], J['thigh.L']));
  const clips = {
    Idle: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; spine(G, 0, 1.5 * s); head(G, 2 * s, 8 * Math.sin(2 * Math.PI * t + 1)); arm(G, 'L', 10 + 1.5 * s, 2, 10); arm(G, 'R', 10 + 1.5 * s, 2, 10); legs(G, 'L', 0, 0); legs(G, 'R', 0, 0); return { G, plant: true, off: [0, 0, 0] }; }],
    Walk: [1.1, t => { const u = 2 * Math.PI * t, s = Math.sin(u), G = {}; spine(G, 5 * s, 3, -9 * s); head(G, -2, -3 * s);
      for (const [k, sg] of [['L', 1], ['R', -1]]) { const ph = sg > 0 ? u : u + Math.PI; legs(G, k, -24 * Math.sin(ph), 6 + 50 * Math.max(0, Math.cos(ph)) ** 1.5, 14 * Math.sin(ph) - 6); arm(G, k, 9, 20 * Math.sin(ph), 16 + 10 * Math.max(0, -Math.sin(ph))); }
      return { G, plant: true, off: mulS(U, .008 * H * Math.cos(2 * u)) }; }],
    Run: [.66, t => { const u = 2 * Math.PI * t, s = Math.sin(u), G = {}; spine(G, 8 * s, 14, -14 * s); head(G, -8, 0);
      for (const [k, sg] of [['L', 1], ['R', -1]]) { const ph = sg > 0 ? u : u + Math.PI; legs(G, k, -42 * Math.sin(ph) - 8, 22 + 85 * Math.max(0, Math.cos(ph)) ** 1.2, 20 * Math.sin(ph)); arm(G, k, 14, 40 * Math.sin(ph), 85); }
      return { G, plant: true, lift: .04 * H * Math.max(0, Math.sin(2 * u)) }; }],
    Wave: [2, t => { const w = Math.sin(4 * Math.PI * t), G = {}; spine(G, 0, 0, 0, -3); head(G, -3, -10); arm(G, 'L', 10, 2, 10); arm(G, 'R', 150, 10, 25 + 30 * w); legs(G, 'L', 0, 0); legs(G, 'R', 0, 0); return { G, plant: true }; }],
    Cheer: [1.6, t => { const u = Math.sin(2 * Math.PI * t), b = Math.max(0, Math.sin(2 * Math.PI * t)), G = {}; spine(G, 0, -5 * b); head(G, -12 * b, 0); arm(G, 'L', 160 - 15 * u, 10, 20); arm(G, 'R', 160 - 15 * u, 10, 20); legs(G, 'L', -10 * (1 - b), 20 * (1 - b), -10 * (1 - b)); legs(G, 'R', -10 * (1 - b), 20 * (1 - b), -10 * (1 - b)); return { G, plant: true, lift: .05 * H * b * b }; }],
    Point: [2, t => { const s = Math.sin(2 * Math.PI * t), G = {}; spine(G, -8, 2, -6); head(G, -2, -14 + 2 * s); arm(G, 'L', 10, 0, 12); arm(G, 'R', 12, 82 + 3 * s, 4); legs(G, 'L', -4, 4); legs(G, 'R', 0, 0); return { G, plant: true }; }],
    Talk: [2.5, t => { const u = 2 * Math.PI * t, G = {}; spine(G, 3 * Math.sin(u), 2, 3 * Math.sin(u)); head(G, 5 * Math.sin(2 * u), 6 * Math.sin(u)); arm(G, 'L', 18 + 6 * Math.sin(u), 18, 70 + 15 * Math.sin(2 * u + 1)); arm(G, 'R', 18 + 6 * Math.sin(u + 2), 18, 70 + 15 * Math.sin(2 * u)); legs(G, 'L', 0, 0); legs(G, 'R', 0, 0); return { G, plant: true }; }],
    Sit: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; spine(G, 0, 10 + s); head(G, -6, 8 * Math.sin(2 * Math.PI * t + 1)); arm(G, 'L', 12, 42, 40); arm(G, 'R', 12, 42, 40); legs(G, 'L', -86, 88, -2); legs(G, 'R', -86, 88, -2); return { G, plant: true, seat: thighLen }; }],
  };
  if (!extended) return clips;
  // Extended set for the build pipeline (app-builds `rig`, 2026-11-29; PDF 18 motions). Same hand-keyed method as above:
  // procedural keyframes on the 17-bone skeleton, in place (root speeds are written to the rig notes as root motion).
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  Object.assign(clips, {
    Jog: [.8, t => { const u = 2 * Math.PI * t, s = Math.sin(u), G = {}; spine(G, 6 * s, 8, -11 * s); head(G, -4, 0);
      for (const [k, sg] of [['L', 1], ['R', -1]]) { const ph = sg > 0 ? u : u + Math.PI; legs(G, k, -32 * Math.sin(ph) - 4, 12 + 65 * Math.max(0, Math.cos(ph)) ** 1.3, 16 * Math.sin(ph) - 4); arm(G, k, 12, 30 * Math.sin(ph), 70); }
      return { G, plant: true, lift: .02 * H * Math.max(0, Math.sin(2 * u)) }; }],
    Crouch: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; spine(G, 0, 24 + 1.5 * s); head(G, -14, 6 * Math.sin(2 * Math.PI * t + 1)); arm(G, 'L', 14, 30, 50); arm(G, 'R', 14, 30, 50);
      legs(G, 'L', -62, 104, -40); legs(G, 'R', -58, 100, -40); return { G, plant: true }; }],
    Jump: [1.3, t => { const prep = ease(t / .22) * (1 - ease((t - .22) / .08)), air = t > .26 && t < .66 ? Math.sin(Math.PI * (t - .26) / .4) : 0, land = t >= .66 ? Math.sin(Math.PI * Math.min(1, (t - .66) / .34)) : 0, c = Math.max(prep, .7 * land), G = {};
      spine(G, 0, 22 * c - 4 * air); head(G, -10 * c, 0); for (const k of 'LR') { arm(G, k, 14 + 20 * air, -30 * c + 140 * air, 20 + 30 * c); legs(G, k, -55 * c - 18 * air, 95 * c + 30 * air, -35 * c + 20 * air); }
      return { G, plant: true, lift: .32 * H * air }; }],
    Climb: [1.4, t => { const u = 2 * Math.PI * t, G = {}; spine(G, 0, 6, 0, 3 * Math.sin(u)); head(G, -18, 0);
      for (const [k, sg] of [['L', 1], ['R', -1]]) { const ph = sg > 0 ? u : u + Math.PI, up = .5 + .5 * Math.sin(ph); arm(G, k, 18, 120 + 45 * up, 70 - 55 * up); legs(G, k, -15 - 55 * (1 - up), 25 + 80 * (1 - up), -10); }
      return { G, plant: false }; }],
    Swim: [1.6, t => { const u = 2 * Math.PI * t, G = {}; G.hips = qaa(Lt, 78); G.spine = qmul(G.hips, qaa(U, 6 * Math.sin(u))); G.chest = qmul(G.spine, qaa(F, 10 * Math.sin(u))); head(G, -55, 12 * Math.sin(u));
      for (const [k, sg] of [['L', 1], ['R', -1]]) { const ph = sg > 0 ? u : u + Math.PI; arm(G, k, 14, 90 + 95 * Math.sin(ph), 20 + 25 * Math.max(0, -Math.cos(ph))); legs(G, k, 14 * Math.sin(4 * u + (sg > 0 ? 0 : Math.PI)), 12, 30); }
      return { G, plant: false, off: mulS(U, -.35 * H) }; }],
    Combat: [1.2, t => { const jab = t > .2 && t < .55 ? Math.sin(Math.PI * (t - .2) / .35) : 0, cross_ = t > .55 && t < .95 ? Math.sin(Math.PI * (t - .55) / .4) : 0, G = {};
      spine(G, -18 + 24 * cross_, 6, -8 * jab + 14 * cross_); head(G, -4, 14);
      arm(G, 'L', 16, 70 + 15 * jab, 110 - 100 * jab); arm(G, 'R', 16, 60 + 25 * cross_, 120 - 105 * cross_); legs(G, 'L', -18, 22, -6); legs(G, 'R', 12, 20, 6);
      return { G, plant: true }; }],
    Hit: [.8, t => { const e = Math.sin(Math.PI * Math.min(1, t / .35)) * (t < .35 ? 1 : Math.exp(-6 * (t - .35))), G = {};
      spine(G, 10 * e, -18 * e, 8 * e, -6 * e); head(G, -22 * e, 10 * e); arm(G, 'L', 10 + 30 * e, -10 * e, 20 + 30 * e); arm(G, 'R', 10 + 30 * e, -10 * e, 20 + 30 * e);
      legs(G, 'L', -8 * e, 18 * e, -6 * e); legs(G, 'R', 6 * e, 10 * e, 0); return { G, plant: true }; }],
    Recovery: [1.6, t => { const c = 1 - ease(t / .85), G = {}; spine(G, 0, 38 * c); head(G, -20 * c, 0); arm(G, 'L', 16, 40 * c, 50 * c + 10); arm(G, 'R', 16, 55 * c, 60 * c + 10);
      legs(G, 'L', -80 * c, 125 * c, -45 * c); legs(G, 'R', -40 * c, 110 * c, 20 * c); return { G, plant: true }; }],
  });
  return clips;
}
function quadClips(sk, extended = false) {
  const { fr, H, J } = sk, Lt = fr.L, U = fr.U;
  const body = (G, pitch = 0, roll = 0, yaw = 0) => { G.hips = qmul(qaa(U, yaw), qmul(qaa(fr.F, roll), qaa(Lt, pitch))); G.chest = G.hips; };
  const neck = (G, nod, turn) => { G.neck = qmul(G.chest, qmul(qaa(U, turn * .5), qaa(Lt, nod * .5))); G.head = qmul(G.neck, qmul(qaa(U, turn * .5), qaa(Lt, nod * .5))); };
  const tail = (G, sway, lift) => { if (!sk.tail) return; G.tail1 = qmul(G.hips, qmul(qaa(U, sway), qaa(Lt, lift))); G.tail2 = qmul(G.tail1, qmul(qaa(U, sway * 1.2), qaa(Lt, lift * .5))); };
  const leg = (G, k, top, mid, low) => { const p = k[0] === 'F' ? G.chest : G.hips, s = k[0] === 'F' ? 1 : -1; G['leg' + k] = qmul(p, qaa(Lt, top)); G['leg' + k + '_knee'] = qmul(G['leg' + k], qaa(Lt, s * mid)); G['leg' + k + '_ankle'] = qmul(G['leg' + k + '_knee'], qaa(Lt, low)); };
  const gait = (G, t, ph, swing, lift) => { for (const k of LEGS) { const u = 2 * Math.PI * (t + ph[k]), s = Math.sin(u), up = Math.max(0, Math.cos(u)) ** 1.4; leg(G, k, -swing * s, lift * up, -.5 * lift * up * (k[0] === 'F' ? 1 : -1) * .6); } };
  const legLen = len(sub(J.legRL, J.legRL_ankle));
  const clips = {
    Idle: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; body(G, .8 * s); neck(G, 4 * s, 10 * Math.sin(2 * Math.PI * t + 1)); tail(G, 10 * s, 0); for (const k of LEGS) leg(G, k, 0, 0, 0); return { G, plant: true, off: mulS(U, .004 * H * s) }; }],
    Walk: [1.2, t => { const G = {}; body(G, 0, 1.5 * Math.sin(2 * Math.PI * t), 2 * Math.sin(2 * Math.PI * t)); neck(G, 4 * Math.sin(4 * Math.PI * t), -3 * Math.sin(2 * Math.PI * t)); tail(G, 8 * Math.sin(2 * Math.PI * t + 1), 0);
      gait(G, t, { RL: 0, FL: .25, RR: .5, FR: .75 }, 20, 42); return { G, plant: true, off: mulS(U, -.01 * H * Math.cos(4 * Math.PI * t)) }; }],
    Run: [.6, t => { const G = {}, s = Math.sin(2 * Math.PI * t); body(G, 5 * s); neck(G, -8 * s, 0); tail(G, 5 * s, -8);
      gait(G, t, { RL: 0, RR: .08, FL: .5, FR: .58 }, 36, 75); return { G, plant: true, lift: .06 * H * Math.max(0, Math.sin(2 * Math.PI * t + 1)) }; }],
    Sit: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; body(G, -32); neck(G, 22 + s, 8 * Math.sin(2 * Math.PI * t + 1)); tail(G, 4 * s, 30);
      for (const k of ['FL', 'FR']) leg(G, k, 32, 0, 0); for (const k of ['RL', 'RR']) leg(G, k, -55, 140, -80); return { G, plant: 'front', sitDrop: .55 * legLen }; }],
    Lay: [3, t => { const s = Math.sin(2 * Math.PI * t), G = {}; body(G, 0); neck(G, -10 + s, 6 * Math.sin(2 * Math.PI * t + 1)); tail(G, 6 * s, 10);
      // sphinx pose: elbows tucked back under the chest, forearms flat forward; thighs forward, shins folded back under the hips
      for (const k of ['FL', 'FR']) leg(G, k, 45, -135, 85); for (const k of ['RL', 'RR']) leg(G, k, -75, -165, -85); return { G, plant: false, off: mulS(U, -sk.belly * .92) }; }],
  };
  if (!extended) return clips;
  // Extended set for the build pipeline (app-builds `rig`): trot, leap, paddle, strike, flinch and get up, in place.
  Object.assign(clips, {
    Jog: [.85, t => { const G = {}, s = Math.sin(4 * Math.PI * t); body(G, 1.5 * s); neck(G, -4 * s, 0); tail(G, 6 * Math.sin(2 * Math.PI * t), -4);
      gait(G, t, { RL: 0, FR: 0, RR: .5, FL: .5 }, 28, 58); return { G, plant: true, lift: .02 * H * Math.max(0, s) }; }],
    Jump: [1.3, t => { const prep = t < .3 ? Math.sin(Math.PI * t / .3) : 0, air = t > .25 && t < .7 ? Math.sin(Math.PI * (t - .25) / .45) : 0, land = t >= .7 ? Math.sin(Math.PI * (t - .7) / .3) : 0, G = {};
      body(G, -14 * air * (t < .47 ? 1 : -1) - 6 * prep); neck(G, -10 * air + 10 * land, 0); tail(G, 0, 15 * air);
      for (const k of ['FL', 'FR']) leg(G, k, 50 * air - 15 * prep, 40 * (prep + land), 0); for (const k of ['RL', 'RR']) leg(G, k, -40 * air + 30 * prep, 70 * prep + 30 * land, -20 * prep);
      return { G, plant: true, lift: .3 * H * air }; }],
    Swim: [1.4, t => { const G = {}; body(G, -8); neck(G, 22, 6 * Math.sin(2 * Math.PI * t)); tail(G, 14 * Math.sin(2 * Math.PI * t), 0);
      gait(G, t, { RL: 0, FR: 0, RR: .5, FL: .5 }, 30, 70); return { G, plant: false, off: mulS(U, -.45 * H) }; }],
    Combat: [1.1, t => { const e = t > .25 && t < .7 ? Math.sin(Math.PI * (t - .25) / .45) : 0, G = {}; body(G, 6 - 10 * e); neck(G, -18 * e, 0); tail(G, 0, 20 * e);
      for (const k of ['FL', 'FR']) leg(G, k, 15 * e, 20, 0); for (const k of ['RL', 'RR']) leg(G, k, -10 * e, 30 + 10 * e, -10); return { G, plant: true }; }],
    Hit: [.8, t => { const e = Math.sin(Math.PI * Math.min(1, t / .35)) * (t < .35 ? 1 : Math.exp(-6 * (t - .35))), G = {}; body(G, 8 * e, 10 * e); neck(G, 18 * e, -15 * e); tail(G, 10 * e, -10 * e);
      for (const k of LEGS) leg(G, k, 0, 15 * e, 0); return { G, plant: true }; }],
    Recovery: [1.6, t => { const c = 1 - Math.min(1, t / .85), G = {}; body(G, 0); neck(G, -10 * c, 0); tail(G, 0, 5 * c);
      for (const k of ['FL', 'FR']) leg(G, k, 45 * c, -135 * c, 85 * c); for (const k of ['RL', 'RR']) leg(G, k, -75 * c, -165 * c, -85 * c); return { G, plant: c < .4, off: mulS(U, -sk.belly * .92 * c) }; }],
  });
  return clips;
}

/* ---------- mouth: a jaw bone under the head when the model carries jaw weights (recon/creatures_v2/mouth.py) ---------- */
function addJaw(json, sk) {
  const m = json.extras?.mouth, hasW = (json.meshes || []).some(me => me.primitives.some(p => p.attributes?._JAW != null));
  if (!m || !hasW || !sk.J.head || !Array.isArray(m.hinge)) return null;
  sk.J.jaw = m.hinge.map(Number); sk.J._jawtip = (m.tip || sk.J._nose || sk.J.head).map(Number);
  sk.bones.push('jaw'); sk.parent.jaw = 'head'; sk.seg.jaw = ['jaw', '_jawtip'];
  sk.notes.push('Mouth: the jaw opens (Eat, Browse, Roar, a pant in Run); shut at rest.');
  return { gape: +m.gape_deg || 28 };
}
function mouthClips(sk, clips, mouth) {
  const Lt = sk.fr.L, U = sk.fr.U, g = mouth.gape, out = {};
  const headRot = G => G.head || G.neck || G.chest || G.hips || Q0;
  const jaw = (G, deg) => { G.jaw = qmul(headRot(G), qaa(Lt, deg)); };   // + opens (the front of the jaw drops)
  // shut at rest (animals breathe through the nose; an open crack shows the inside of the mouth), a pant when running
  const extra = { Run: t => 3 + 1.5 * Math.sin(4 * Math.PI * t) };
  for (const [name, [dur, fn]] of Object.entries(clips)) out[name] = [dur, t => { const r = fn(t); jaw(r.G, extra[name] ? extra[name](t) : 0); return r; }];
  const ease = x => x * x * (3 - 2 * x), hold = (t, a, b, c, d) => t < a ? 0 : t < b ? ease((t - a) / (b - a)) : t < c ? 1 : t < d ? 1 - ease((t - c) / (d - c)) : 0;
  const base = clips.Idle[1];
  // Eat: head down to the ground, a few bites and chews, back up
  out.Eat = [5, t => { const r = base(0), G = r.G, k = hold(t, .05, .3, .75, .95), chew = Math.max(0, Math.sin(2 * Math.PI * 6 * t));
    G.neck = qmul(G.chest || G.hips || Q0, qaa(Lt, 38 * k)); G.head = qmul(G.neck, qaa(Lt, 22 * k)); jaw(G, k * (.15 + .55 * chew) * g); return r; }];
  // Browse: neck up, reach into the treetops, bite and pull back, chew with the head up
  out.Browse = [6, t => { const r = base(0), G = r.G, k = hold(t, .05, .3, .8, .97), pull = hold(t, .42, .48, .5, .6);
    const bite = t > .3 && t < .45 ? Math.sin(Math.PI * (t - .3) / .15) : 0, chew = t > .55 && t < .8 ? Math.max(0, Math.sin(2 * Math.PI * 5 * (t - .55) / .25)) : 0;
    G.neck = qmul(G.chest || G.hips || Q0, qaa(Lt, -44 * k + 8 * pull)); G.head = qmul(G.neck, qaa(Lt, 30 * k - 6 * pull)); jaw(G, (bite * .9 + chew * .35) * g); return r; }];
  // Roar: head up and forward, mouth wide, a shake, then close
  out.Roar = [3, t => { const r = base(0), G = r.G, k = hold(t, .05, .25, .7, .9), shake = 6 * k * Math.sin(2 * Math.PI * 7 * t);
    G.neck = qmul(G.chest || G.hips || Q0, qmul(qaa(U, shake * .5), qaa(Lt, -12 * k))); G.head = qmul(G.neck, qmul(qaa(U, shake * .5), qaa(Lt, -14 * k))); jaw(G, k * 1.25 * g); return r; }];
  return out;
}

/* forward kinematics for one frame: world joint positions given world rotations G (rest has no rotation) */
function fk(sk, G, rootOff = [0, 0, 0]) {
  const W = {}, R = {};
  for (const b of sk.bones) { const p = sk.parent[b]; R[b] = G[b] || (p ? R[p] : Q0); W[b] = p ? add(W[p], qrot(R[p], sub(sk.J[b], sk.J[p]))) : add(sk.J[b], rootOff); }
  return W;
}
function frameOut(sk, fn, t) {
  const r = fn(t), G = r.G; for (const b of sk.bones) if (!G[b]) { const p = sk.parent[b]; G[b] = p ? G[p] || Q0 : Q0; }
  // fill parents first so children default to their parent's turn
  let off = r.off || [0, 0, 0];
  const feet = sk.kind === 'humanoid' ? ['foot.L', 'foot.R'] : (sk.kind === 'biped' || sk.kind === 'flyer') ? ['legRL_ankle', 'legRR_ankle'] : (r.plant === 'front' ? ['legFL_ankle', 'legFR_ankle'] : LEGS.map(k => 'leg' + k + '_ankle'));
  if (r.plant) { const W = fk(sk, G, [0, 0, 0]), lowest = Math.min(...feet.map(f => dot(sub(W[f], sk.fr.c), sk.fr.U))), rest = Math.min(...feet.map(f => dot(sub(sk.J[f], sk.fr.c), sk.fr.U))); off = add(off, mulS(sk.fr.U, rest - lowest)); }
  if (r.lift) off = add(off, mulS(sk.fr.U, r.lift));
  if (r.seat) off = add(off, mulS(sk.fr.F, -.15 * r.seat));
  const L = {}; for (const b of sk.bones) { const p = sk.parent[b]; L[b] = qn(p ? qmul(qinv(G[p]), G[b]) : G[b]); }
  return { L, off };
}

/* ---------- glTF writing ---------- */
function adder(doc) {
  const { json } = doc;
  const view = (buf, target) => { json.bufferViews.push({ buffer: 0, byteLength: buf.length, ...(target ? { target } : {}) }); doc.views.push(buf); return json.bufferViews.length - 1; };
  return (arr, type, comp = 5126, { target = null, minmax = false, normalized = false } = {}) => {
    const T = comp === 5126 ? Float32Array : comp === 5121 ? Uint8Array : comp === 5123 ? Uint16Array : Uint32Array, a = arr instanceof T ? arr : T.from(arr);
    const dims = { SCALAR: 1, VEC3: 3, VEC4: 4, MAT4: 16 }[type], acc = { bufferView: view(Buffer.from(a.buffer, a.byteOffset, a.byteLength), target), componentType: comp, count: a.length / dims, type };
    if (normalized) acc.normalized = true;
    if (minmax) { acc.min = []; acc.max = []; for (let c = 0; c < dims; c++) { let mn = Infinity, mx = -Infinity; for (let i = c; i < a.length; i += dims) { mn = Math.min(mn, a[i]); mx = Math.max(mx, a[i]); } acc.min.push(Math.fround(mn)); acc.max.push(Math.fround(mx)); } }
    json.accessors.push(acc); return json.accessors.length - 1;
  };
}
/* keep only what the scene still uses (old unskinned meshes and their data are dropped) */
function prune(json) {
  const usedMesh = new Set(json.nodes.filter(n => n.mesh != null).map(n => n.mesh)), mm = new Map(), meshes = [];
  (json.meshes || []).forEach((m, i) => { if (usedMesh.has(i)) { mm.set(i, meshes.length); meshes.push(m); } }); json.meshes = meshes; for (const n of json.nodes) if (n.mesh != null) n.mesh = mm.get(n.mesh);
  const used = new Set(); const use = i => { if (i != null) used.add(i); };
  for (const m of json.meshes) for (const p of m.primitives) { Object.values(p.attributes).forEach(use); use(p.indices); for (const t of p.targets || []) Object.values(t).forEach(use); }
  for (const s of json.skins || []) use(s.inverseBindMatrices);
  for (const a of json.animations || []) for (const s of a.samplers) { use(s.input); use(s.output); }
  const am = new Map(), accs = []; json.accessors.forEach((a, i) => { if (used.has(i)) { am.set(i, accs.length); accs.push(a); } }); json.accessors = accs;
  const r = i => am.get(i);
  for (const m of json.meshes) for (const p of m.primitives) { for (const k in p.attributes) p.attributes[k] = r(p.attributes[k]); if (p.indices != null) p.indices = r(p.indices); for (const t of p.targets || []) for (const k in t) t[k] = r(t[k]); }
  for (const s of json.skins || []) if (s.inverseBindMatrices != null) s.inverseBindMatrices = r(s.inverseBindMatrices);
  for (const a of json.animations || []) for (const s of a.samplers) { s.input = r(s.input); s.output = r(s.output); }
}

// The rigger bakes each primitive into model space, then creates new skinned
// nodes. Recreate authored Closet groups in that same coordinate space rather
// than parenting the baked nodes under the old (possibly scaled) transforms.
function authoredRigOptions(json) {
  const parents = new Map();
  json.nodes.forEach((n, i) => (n.children || []).forEach(c => parents.set(c, i)));
  const groups = new Map(), keys = ['mf_layer', 'mf_option', 'mf_label', 'mf_default', 'mf_keep'];
  const created = [];
  const parentFor = i => {
    for (let n = i, seen = new Set(); Number.isInteger(n) && !seen.has(n); n = parents.get(n)) {
      seen.add(n);
      if (groups.has(n)) return groups.get(n);
      const node = json.nodes[n], e = node?.extras;
      if (typeof e?.mf_layer !== 'string' || !e.mf_layer || typeof e.mf_option !== 'string' || !e.mf_option) continue;
      const extras = Object.fromEntries(keys.filter(k => Object.hasOwn(e, k)).map(k => [k, e[k]]));
      const group = json.nodes.length;
      json.nodes.push({ name: (node.name || 'Wardrobe') + '_option', extras, children: [] });
      groups.set(n, group); created.push(group);
      // Prevent the original, now meshless, option from being listed twice.
      for (const k of keys) delete e[k];
      return group;
    }
    return null;
  };
  return { parentFor, created };
}

// Only plain morph-weight clips can survive adding a new skeleton. Reparenting
// baked vertices must not overwrite a source body/node animation.
function morphOnlyClips(json) {
  const clips = json.animations || [];
  return clips.every(a => a.channels?.length && a.channels.every(c => {
    const node = json.nodes?.[c.target?.node], mesh = json.meshes?.[node?.mesh];
    return c.target?.path === 'weights' && !c.target.extensions &&
      mesh?.primitives?.length && mesh.primitives.every(p => p.targets?.length);
  }));
}

function writeSkinned(doc, sk, clips) {
  const { json } = doc, acc = adder(doc), parts = doc.parts.filter(p => !p.skinned), root = json.nodes.length, sceneIx = json.scene || 0;
  const options = sk.kind === 'humanoid' ? authoredRigOptions(json) : null;
  const faceClips = options && morphOnlyClips(json) ? json.animations || [] : [];
  const replaceNode = new Map();
  // skeleton nodes: rig_root -> joints, translation only
  const nodeOf = {}; json.nodes.push({ name: 'rig_root', children: [] });
  sk.bones.forEach(b => { nodeOf[b] = json.nodes.length; const p = sk.parent[b]; json.nodes.push({ name: b, translation: (p ? sub(sk.J[b], sk.J[p]) : sk.J[b]).map(Math.fround) }); });
  for (const b of sk.bones) { const p = sk.parent[b]; (p ? json.nodes[nodeOf[p]] : json.nodes[root]).children = [...((p ? json.nodes[nodeOf[p]] : json.nodes[root]).children || []), nodeOf[b]]; }
  const ibm = new Float32Array(sk.bones.length * 16); sk.bones.forEach((b, i) => { const m = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -sk.J[b][0], -sk.J[b][1], -sk.J[b][2], 1]; ibm.set(m, i * 16); });
  json.skins = [{ name: 'rig', skeleton: root, joints: sk.bones.map(b => nodeOf[b]), inverseBindMatrices: acc(ibm, 'MAT4') }];
  // skinned meshes: the old pieces with their points in model space, plus which bones move them
  const G = gridIndex(sk.P, .04 * sk.H), meshNodes = [];
  let worst = 0, verts = 0;
  for (const pt of parts) {
    const old = json.meshes[pt.mesh], prims = [];
    for (const p of pt.prims) {
      const jawAcc = old.primitives[p.k].attributes?._JAW; p.jaw = jawAcc != null && sk.J.jaw ? accessorF(doc, jawAcc) : null;
      const prim = JSON.parse(JSON.stringify(old.primitives[p.k])), { joints, weights } = primWeights(sk, p, G, .04 * sk.H);
      delete prim.attributes._JAW;
      for (let i = 0; i < weights.length; i += 4) worst = Math.max(worst, Math.abs(1 - (weights[i] + weights[i + 1] + weights[i + 2] + weights[i + 3])));
      verts += p.pos.length / 3;
      prim.attributes.POSITION = acc(Float32Array.from(p.pos), 'VEC3', 5126, { target: 34962, minmax: true });
      if (p.nor) prim.attributes.NORMAL = acc(Float32Array.from(p.nor), 'VEC3', 5126, { target: 34962 }); else delete prim.attributes.NORMAL;
      delete prim.attributes.TANGENT;
      prim.attributes.JOINTS_0 = acc(joints, 'VEC4', 5121, { target: 34962 }); prim.attributes.WEIGHTS_0 = acc(weights, 'VEC4', 5126, { target: 34962 });
      if (prim.targets) { // morph shapes: move them into model space with the piece
        const m = pt.matrix, lin = [m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]], ident = lin.every((v, i) => Math.abs(v - [1, 0, 0, 0, 1, 0, 0, 0, 1][i]) < 1e-9);
        prim.targets = prim.targets.map(t => { const o = {}; if (t.POSITION != null) { if (ident) o.POSITION = t.POSITION; else { const d = accessorF(doc, t.POSITION), out = new Float32Array(d.length); for (let i = 0; i < d.length; i += 3) for (let r = 0; r < 3; r++) out[i + r] = lin[r] * d[i] + lin[3 + r] * d[i + 1] + lin[6 + r] * d[i + 2]; o.POSITION = acc(out, 'VEC3', 5126, { minmax: true }); } } return o; });
      }
      prims.push(prim);
    }
    json.meshes.push({ name: (old.name || pt.name) + '_rigged', primitives: prims, ...(old.weights ? { weights: old.weights } : {}), ...(old.extras ? { extras: old.extras } : {}) });
    const src = json.nodes[pt.node], parent = options?.parentFor(pt.node);
    const node = { name: pt.name, mesh: json.meshes.length - 1, skin: 0 };
    // These per-mesh paint tags are independent of its transforms.
    if (options && src?.extras) {
      const extras = Object.fromEntries(['mf_part', 'mf_vc_tint'].filter(k => Object.hasOwn(src.extras, k)).map(k => [k, src.extras[k]]));
      if (Object.keys(extras).length) node.extras = extras;
    }
    if (options && Array.isArray(src?.weights) && src.weights.length === prims[0]?.targets?.length &&
        src.weights.every(Number.isFinite)) {
      node.weights = src.weights.slice();
      delete src.weights;
    }
    const ni = json.nodes.length;
    json.nodes.push(node);
    if (options && pt.node >= 0) replaceNode.set(pt.node, ni);
    if (parent != null) json.nodes[parent].children.push(ni); else meshNodes.push(ni);
    if (src) delete src.mesh;
  }
  const sc = json.scenes[sceneIx]; sc.nodes = [...sc.nodes, root, ...meshNodes, ...(options?.created || [])];
  // clips
  json.animations = [];
  const rootB = sk.bones[0], restT = b => sk.parent[b] ? sub(sk.J[b], sk.J[sk.parent[b]]) : sk.J[b];
  for (const [name, [dur, fn]] of Object.entries(clips)) {
    const nf = Math.round(dur * FPS), T = Float32Array.from({ length: nf + 1 }, (_, k) => k / FPS), frames = [];
    for (let k = 0; k <= nf; k++) frames.push(frameOut(sk, fn, (k % nf) / nf));
    const input = acc(T, 'SCALAR', 5126, { minmax: true }), samplers = [], channels = []; let hold2 = null;
    for (const b of sk.bones) {
      const Q = new Float32Array((nf + 1) * 4); let moved = false;
      frames.forEach((f, k) => { let q = f.L[b]; if (k && dot4(q, Q.subarray((k - 1) * 4, k * 4)) < 0) q = q.map(x => -x); Q.set(q, k * 4); if (Math.abs(q[3]) < .99999) moved = true; });
      // a bone this clip leaves still gets a two-key hold, so a player switching clips puts it back (Edgar 2026-11-29: a
      // jaw left open by Roar stayed open in Idle)
      if (!moved) { hold2 = hold2 || acc(Float32Array.from([0, dur]), 'SCALAR', 5126, { minmax: true });
        samplers.push({ input: hold2, output: acc(Float32Array.from([...Q.subarray(0, 4), ...Q.subarray(0, 4)]), 'VEC4'), interpolation: 'LINEAR' });
        channels.push({ sampler: samplers.length - 1, target: { node: nodeOf[b], path: 'rotation' } }); continue; }
      samplers.push({ input, output: acc(Q, 'VEC4'), interpolation: 'LINEAR' }); channels.push({ sampler: samplers.length - 1, target: { node: nodeOf[b], path: 'rotation' } });
    }
    const Tr = new Float32Array((nf + 1) * 3); frames.forEach((f, k) => Tr.set(add(restT(rootB), f.off), k * 3));
    samplers.push({ input, output: acc(Tr, 'VEC3'), interpolation: 'LINEAR' }); channels.push({ sampler: samplers.length - 1, target: { node: nodeOf[rootB], path: 'translation' } });
    json.animations.push({ name, samplers, channels });
  }
  const clipNames = new Set(json.animations.map(a => a.name));
  for (const source of faceClips) {
    const label = source.name || 'Face clip';
    let name = label, suffix = 1;
    while (clipNames.has(name)) name = label + ' (face ' + suffix++ + ')';
    clipNames.add(name);
    json.animations.push({
      ...source, name,
      channels: source.channels.map(c => ({ ...c, target: { ...c.target, node: replaceNode.get(c.target.node) } })),
    });
  }
  return { worst, verts, clipNames: [...clipNames] };
}
const dot4 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
function accessorF(doc, i) { // float copy of an accessor (used for morph shapes)
  const a = doc.json.accessors[i], v = doc.json.bufferViews[a.bufferView], data = doc.views[a.bufferView], dims = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type];
  const sz = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }[a.componentType], get = { 5120: 'readInt8', 5121: 'readUInt8', 5122: 'readInt16LE', 5123: 'readUInt16LE', 5125: 'readUInt32LE', 5126: 'readFloatLE' }[a.componentType];
  const unit = a.normalized ? { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[a.componentType] || 1 : 1, stride = v.byteStride || dims * sz, out = new Float32Array(a.count * dims);
  for (let k = 0; k < a.count; k++) for (let c = 0; c < dims; c++) out[k * dims + c] = data[get]((a.byteOffset || 0) + k * stride + c * sz) / unit;
  return out;
}

/* ================================================================== vehicles: wheels, propellers, rotors */
function nodeWorld(json) {
  const nodes = json.nodes, par = new Array(nodes.length).fill(-1); nodes.forEach((n, i) => (n.children || []).forEach(c => par[c] = i));
  const trs = n => { if (n.matrix) return n.matrix.slice(); const [x, y, z, w] = n.rotation || [0, 0, 0, 1], [sx, sy, sz] = n.scale || [1, 1, 1], [tx, ty, tz] = n.translation || [0, 0, 0];
    return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0, 2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0, 2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1]; };
  const mul = (a, b) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; };
  const W = []; const w = i => W[i] || (W[i] = par[i] < 0 ? trs(nodes[i]) : mul(w(par[i]), trs(nodes[i])));
  return { par, w, trs, mul };
}
function vehicleRig(doc, title) {
  const { json } = doc, nodes = json.nodes || [], { par, w, trs, mul } = nodeWorld(json);
  // a spinning assembly is the highest node whose name says wheel / prop / rotor (its children turn with it)
  const named = i => SPIN.test(nodes[i].name || '') && !NOT_SPIN.test(nodes[i].name || '');
  const tops = nodes.map((_, i) => i).filter(i => named(i) && !(function up(j) { return j >= 0 && (named(j) || up(par[j])); })(par[i]));
  const geom = new Map(); for (const pt of doc.parts) if (pt.node >= 0) geom.set(pt.node, pt);
  const under = i => { const out = []; const go = j => { if (geom.has(j)) out.push(geom.get(j)); (nodes[j].children || []).forEach(go); }; go(i); return out; };
  const all = boxOf(allPoints(doc, 200000));
  const items = [];
  for (const i of tops) {
    const pts = under(i); if (!pts.length) continue;
    const P = []; for (const pt of pts) for (const q of pt.prims) for (let k = 0; k < q.pos.length; k += 3 * Math.max(1, Math.floor(q.pos.length / 3 / 4000))) P.push(q.pos[k], q.pos[k + 1], q.pos[k + 2]);
    const b = boxOf(P), nm = nodes[i].name || '', prop = /prop|rotor|fan/i.test(nm);
    // axle: the thinnest direction of a wheel; a main rotor turns about up, a propeller about its thinnest direction
    let axis = [0, 0, 0]; const thin = b.size.indexOf(Math.min(...b.size)); axis[thin] = 1;
    if (/rotor/i.test(nm) && !/tail/i.test(nm)) axis = [0, 1, 0];
    const front = /front|_f($|[lr_])|^wheel_f/i.test(nm) || (!/rear|back|_r($|[lr_])/i.test(nm) && b.center[2] < all.center[2] - .15 * all.size[2]);
    items.push({ node: i, name: nm, center: b.center, axis, radius: Math.max(...b.size) / 2, prop, steer: !prop && front && !/bike|motorcycle/i.test(title || '') });
  }
  if (!items.length) return null;
  // put each assembly under a pivot at its centre, so it turns in place
  const pivots = [];
  for (const it of items) {
    const p = par[it.node], pw = p >= 0 ? w(p) : [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
    const inv3 = invAffine(pw), cLocal = xf(inv3, it.center, 1), axLocal = norm(xf(inv3, it.axis, 0)), upLocal = norm(xf(inv3, [0, 1, 0], 0));
    const pv = nodes.length; nodes.push({ name: it.name + '_pivot', translation: cLocal, children: [it.node] });
    const m = trs(nodes[it.node]); m[12] -= cLocal[0]; m[13] -= cLocal[1]; m[14] -= cLocal[2];
    delete nodes[it.node].translation; delete nodes[it.node].rotation; delete nodes[it.node].scale; nodes[it.node].matrix = m;
    if (p >= 0) nodes[p].children = nodes[p].children.map(c => c === it.node ? pv : c);
    else { for (const s of json.scenes) s.nodes = s.nodes.map(c => c === it.node ? pv : c); }
    pivots.push({ ...it, pv, ax: axLocal, up: upLocal });
  }
  const acc = adder(doc), wheels = pivots.filter(p => !p.prop), props = pivots.filter(p => p.prop);
  json.animations = [];
  // which way is "forward roll": vehicles face -Z in ModelForge, so the top of a wheel moves toward -Z
  const rollSign = p => { const t = cross(p.ax, [0, 1, 0]); return t[2] > 0 ? 1 : -1; };
  const clip = (name, dur, fn) => {
    const nf = Math.round(dur * FPS), T = Float32Array.from({ length: nf + 1 }, (_, k) => k / FPS), input = acc(T, 'SCALAR', 5126, { minmax: true }), samplers = [], channels = [];
    for (const p of pivots) { const Q = new Float32Array((nf + 1) * 4); for (let k = 0; k <= nf; k++) { let q = fn(p, k / nf); if (k && dot4(q, Q.subarray((k - 1) * 4, k * 4)) < 0) q = q.map(x => -x); Q.set(q, k * 4); }
      samplers.push({ input, output: acc(Q, 'VEC4'), interpolation: 'LINEAR' }); channels.push({ sampler: samplers.length - 1, target: { node: p.pv, path: 'rotation' } }); }
    json.animations.push({ name, samplers, channels });
  };
  const propSpin = (p, t) => qaa(p.ax, 360 * 4 * t);
  const clips = [];
  if (wheels.length) {
    clip('Drive', 1, (p, t) => p.prop ? propSpin(p, t) : qaa(p.ax, rollSign(p) * 360 * t)); clips.push('Drive');
    if (wheels.some(x => x.steer)) { clip('Steer', 4, (p, t) => p.prop ? propSpin(p, t) : qmul(p.steer ? qaa(p.up, 24 * Math.sin(2 * Math.PI * t)) : Q0, qaa(p.ax, rollSign(p) * 360 * 2 * t))); clips.push('Steer'); }
  }
  if (props.length) { clip('Engines on', 1, (p, t) => p.prop ? propSpin(p, t) : Q0); clips.push('Engines on'); }
  return { clips, wheels: wheels.map(x => x.name), props: props.map(x => x.name), steer: wheels.filter(x => x.steer).map(x => x.name) };
}
function invAffine(m) { // inverse of a column-major 4x4 affine matrix
  const a = [m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]], det = a[0] * (a[4] * a[8] - a[5] * a[7]) - a[3] * (a[1] * a[8] - a[2] * a[7]) + a[6] * (a[1] * a[5] - a[2] * a[4]);
  const i = [(a[4] * a[8] - a[5] * a[7]) / det, (a[2] * a[7] - a[1] * a[8]) / det, (a[1] * a[5] - a[2] * a[4]) / det, (a[5] * a[6] - a[3] * a[8]) / det, (a[0] * a[8] - a[2] * a[6]) / det, (a[2] * a[3] - a[0] * a[5]) / det, (a[3] * a[7] - a[4] * a[6]) / det, (a[1] * a[6] - a[0] * a[7]) / det, (a[0] * a[4] - a[1] * a[3]) / det];
  const t = [m[12], m[13], m[14]], it = [-(i[0] * t[0] + i[3] * t[1] + i[6] * t[2]), -(i[1] * t[0] + i[4] * t[1] + i[7] * t[2]), -(i[2] * t[0] + i[5] * t[1] + i[8] * t[2])];
  return [i[0], i[1], i[2], 0, i[3], i[4], i[5], 0, i[6], i[7], i[8], 0, it[0], it[1], it[2], 1];
}
const xf = (m, p, w) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12] * w, m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13] * w, m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14] * w];

/* ================================================================== entry point */
const FLYER_WORDS = /pter|bird|eagle|hawk|falcon|owl|\bbat\b|dragon|wing/i;
function classify(doc, kind, P, box, title = '') {
  const k = String(kind || '');
  const hasSpin = (doc.json.nodes || []).some(n => SPIN.test(n.name || '') && !NOT_SPIN.test(n.name || ''));
  if (VEHICLE_KINDS.test(k)) return 'vehicle';
  if (PERSON_KINDS.test(k)) return 'humanoid';
  const horiz = Math.max(box.size[0], box.size[2]);
  // Winged: widest across x, but what touches the ground sits in the middle (feet under the body, wingtips in the air).
  // An animal lying along x instead has feet at both ends. Or it is named as a flyer.
  const yg = box.mn[1] + .06 * box.size[1];
  let a = Infinity, b = -Infinity; for (let i = 0; i < P.length; i += 3) if (P[i + 1] < yg) { if (P[i] < a) a = P[i]; if (P[i] > b) b = P[i]; }
  const winged = FLYER_WORDS.test(title) || (box.size[0] > 1.15 * box.size[2] && box.size[0] > 1.15 * box.size[1] && b - a < .3 * box.size[0]);
  if (ANIMAL_KINDS.test(k)) return winged ? 'flyer' : box.size[1] > 1.3 * horiz ? 'humanoid-shaped animal' : 'quadruped';
  if (hasSpin && doc.parts.length > 3) return 'vehicle';
  if (/^(scenery|building|object)$/i.test(k)) return 'none';
  if (box.size[1] > 1.4 * horiz) return 'humanoid';
  return 'none';
}

/* Root motion for the build pipeline: clips stay in place, and the forward (or upward) speed a game should move the root at
   is written beside them, scaled from the model's height. Estimates from typical gaits, not measured. */
const ROOT_SPEED = { humanoid: { Walk: [.8, 'forward'], Jog: [1.45, 'forward'], Run: [2.3, 'forward'], Climb: [.3, 'up'], Swim: [.55, 'forward'] },
  quadruped: { Walk: [.75, 'forward'], Jog: [1.5, 'forward'], Run: [3, 'forward'], Swim: [.5, 'forward'] } };
function rootMotion(sk, names) {
  const t = ROOT_SPEED[sk.kind] || {}, out = {};
  for (const n of names) if (t[n]) out[n] = { speed_mps: +(t[n][0] * sk.H).toFixed(3), axis: t[n][1] };
  return out;
}
/* Hand sockets: empty nodes under each hand joint (humanoid), a little past the wrist toward the fingers, so a game can
   attach a tool or weapon. They carry no weights and do not change the shape. */
function addSockets(json, sk) {
  if (sk.kind !== 'humanoid') return [];
  const made = [];
  for (const s of 'LR') {
    const hi = json.nodes.findIndex(n => n.name === 'hand.' + s); if (hi < 0 || !sk.J['forearm.' + s]) continue;
    const d = norm(sub(sk.J['hand.' + s], sk.J['forearm.' + s])), reach = .045 * sk.H;
    json.nodes.push({ name: 'socket.hand.' + s, translation: mulS(d, reach).map(Math.fround), extras: { socket: true } });
    json.nodes[hi].children = [...(json.nodes[hi].children || []), json.nodes.length - 1]; made.push('socket.hand.' + s);
  }
  return made;
}

// extended + as: the build pipeline (tools/app_builds.mjs `rig` input). `as` forces humanoid / quadruped / flyer instead of
// reading the shape; `extended` adds Jog Crouch Jump Climb Swim Combat Hit Recovery (people) or Jog Jump Swim Combat Hit
// Recovery (four-legged), root-motion speeds and hand sockets. The Workbench's Rig it button keeps its usual set.
export async function rigModel(bytes, { kind = '', title = '', flip = false, legs = 0, extended = false, as = '' } = {}) {
  const doc = await readGLB(Buffer.from(bytes)), { json } = doc;
  const out = (o) => ({ changed: false, done: [], checks: [], ...o });
  const animated = Boolean(json.animations?.length);
  const alreadyMoves = () => {
    const names = (json.animations || []).map(a => a.name).filter(Boolean);
    return out({ already: true, clips: names, notDone: [{ step: 'Rig it', text: 'Rig it', reason: `This model already moves${names.length ? ': ' + names.join(', ') : ''}. Use the move buttons above the view. To rig it again from scratch, go back to the original in Versions first.` }] });
  };
  if (json.skins?.length || (animated && !morphOnlyClips(json))) return alreadyMoves();
  if (!doc.parts.length) return out({ notDone: [{ step: 'Rig it', text: 'Rig it', reason: 'This file has no shapes to rig.' }] });
  const P = allPoints(doc, 120000), box = boxOf(P), before = box;
  const type = ['humanoid', 'quadruped', 'flyer'].includes(as) ? as : classify(doc, kind, P, box, title);
  const partNodes = new Set(doc.parts.filter(p => !p.skinned).map(p => p.node));
  if (animated && (type !== 'humanoid' || json.animations.some(a => a.channels.some(c => !partNodes.has(c.target.node))))) return alreadyMoves();
  const t0 = Date.now();
  if (type === 'none' || type === 'humanoid-shaped animal') return out({ type, notDone: [{ step: 'Rig it', text: 'Rig it', reason: type === 'none' ? 'Rig it works on people and characters, four-legged animals, and vehicles that have separate wheels or propellers. This model is none of those, so nothing was changed.' : 'This animal stands upright like a person (a bird, a T-rex or a bear on its hind legs). Rig it does four-legged animals and people so far; upright animals are not supported yet, so nothing was changed.' }] });
  if (type === 'vehicle') {
    const v = vehicleRig(doc, title);
    if (!v) return out({ type, notDone: [{ step: 'Rig it', text: 'Rig it', reason: 'This vehicle is one piece, so its wheels cannot turn on their own. Split it into named parts first (wheels as their own parts), then Rig it.' }] });
    const b2 = writeGLB(doc), re = await readGLB(b2);
    const checks = [
      { name: 'Wheels and propellers found', pass: true, detail: [v.wheels.length ? v.wheels.length + ' wheels (' + v.wheels.join(', ') + ')' : '', v.props.length ? 'spinning: ' + v.props.join(', ') : '', v.steer.length ? 'steering: ' + v.steer.join(', ') : ''].filter(Boolean).join('; ') },
      { name: 'Shape at rest is unchanged', pass: sameBox(before, boxOf(allPoints(re, 120000, true))), detail: 'size and position before and after' },
      { name: 'Reopens with its moves', pass: (re.json.animations || []).length === v.clips.length, detail: (re.json.animations || []).map(a => a.name).join(', ') },
      ...(v.wheels.length ? [{ name: 'Note', pass: null, detail: 'Doors are not hinged yet, so they stay shut.' }] : [])];
    return { changed: true, bytes: b2, sha256: sha(b2), type, clips: v.clips, done: [{ step: 'Rig it', target: 'vehicle', result: `Moves added: ${v.clips.join(', ')}. ` + [v.wheels.length ? v.wheels.length + ' wheel' + (v.wheels.length === 1 ? '' : 's') + ' turn on their own axles' + (v.steer.length ? ' and the front wheels steer' : '') : '', v.props.length ? v.props.length + ' propeller or rotor part' + (v.props.length > 1 ? 's spin' : ' spins') : ''].filter(Boolean).join('; ') + '.' }], notDone: [], checks, seconds: (Date.now() - t0) / 1000 };
  }
  const sk = type === 'humanoid' ? humanSkeleton(doc, P, box, flip) : type === 'flyer' ? flyerSkeleton(P, box, flip) : quadSkeleton(doc, P, box, flip, legs);
  if (sk.refuse) return out({ type, notDone: [{ step: 'Rig it', text: 'Rig it', reason: sk.refuse + ' Nothing was changed.' }] });
  const mouth = sk.kind !== 'humanoid' && addJaw(json, sk);
  let clips = sk.kind === 'humanoid' ? humanClips(sk, extended) : sk.kind === 'biped' ? bipedClips(sk) : sk.kind === 'flyer' ? flyerClips(sk) : quadClips(sk, extended);
  if (mouth) clips = mouthClips(sk, clips, mouth);
  const { worst, verts, clipNames } = writeSkinned(doc, sk, clips);
  prune(json);
  const sockets = extended ? addSockets(json, sk) : [], root_motion = extended ? rootMotion(sk, Object.keys(clips)) : null;
  json.asset = { ...(json.asset || {}), version: '2.0' };
  const sc = json.scenes[json.scene || 0]; sc.extras = { ...(sc.extras || {}), rig: { made: extended ? 'app-builds auto-rig (Rig it, extended clips)' : 'Rig it', type: sk.kind, bones: sk.bones, clips: clipNames, facing: sk.facing, notes: sk.notes, ...(extended ? { sockets, root_motion, in_place: true } : {}), ...sk.extra } };
  const b2 = writeGLB(doc), re = await readGLB(b2);
  const reClips = (re.json.animations || []).map(a => a.name), reJoints = re.json.skins?.[0]?.joints?.length || 0;
  const checks = [
    { name: 'Skeleton built', pass: reJoints === sk.bones.length, detail: `${reJoints} bones (${sk.kind === 'humanoid' ? 'person' : sk.kind === 'biped' ? 'two-legged animal' : sk.kind === 'flyer' ? 'winged animal' : 'four-legged'}), facing ${sk.facing}` },
    { name: 'Every point follows the skeleton', pass: worst < 1e-5, detail: `${verts.toLocaleString('en-US')} points, weights add up to 1` },
    { name: 'Shape at rest is unchanged', pass: sameBox(before, boxOf(allPoints(re, 120000, true))), detail: 'size and position before and after' },
    { name: 'Reopens with its moves', pass: reClips.length === clipNames.length && reClips.every((n, i) => n === clipNames[i]) && re.json.skins?.length === 1, detail: reClips.join(', ') },
    ...sk.notes.map(t => ({ name: 'Note', pass: null, detail: t }))];
  if (extended) checks.push({ name: 'Hand sockets', pass: sk.kind !== 'humanoid' || (sockets.length === 2 && sockets.every(n => re.json.nodes.some(x => x.name === n))), detail: sockets.join(', ') || 'none (not a person)' });
  return { changed: true, bytes: b2, sha256: sha(b2), type: sk.kind, clips: clipNames, bones: sk.bones, facing: sk.facing, sockets, root_motion,
    done: [{ step: 'Rig it', target: sk.kind === 'humanoid' ? 'person' : sk.kind === 'biped' ? 'two-legged animal' : sk.kind === 'flyer' ? 'winged animal' : 'four-legged animal', result: `${sk.bones.length}-bone skeleton and moves: ${clipNames.join(', ')}. Front found ${sk.facing}.` }],
    notDone: [], checks, seconds: (Date.now() - t0) / 1000 };
}
/* ---------- Animal to character (Edgar 2026-11-30, item 3: "an animal-to-character mode") ----------
   A four-legged animal is stood up on its back legs and rigged as a person, so it walks on two legs, waves and talks with
   the person moves, and the dress room (mf-dress.js) can put clothes, hats and glasses on it. Free, in the server, no GPU.
   How: read its four-legged skeleton from the shape (the same reading as Rig it), pitch the body up about the hips, let
   the front legs hang down and a little out as arms, keep the head looking forward and the tail out behind, put the back
   feet back on the ground, bake that pose into the shape, then Rig it as a person. A rigged animal's own skeleton and moves
   are dropped first (the original stays as version 0). */
export const isStandRequest = t => /\b(stand (it|him|her|them|this) up|(make|turn) (it|him|her|them|this)( animal)? (into )?(a |an )?(character|person|two[- ]legged)|animal[- ]to[- ]character|walk on (its|his|her|their|two) (back |hind )?legs)\b/i.test(String(t || ''));
function stripRig(doc) {
  const { json } = doc; const joints = new Set((json.skins || []).flatMap(s => s.joints || []));
  for (const n of json.nodes || []) { delete n.skin; }
  delete json.skins; delete json.animations;
  for (const m of json.meshes || []) for (const p of m.primitives || []) { delete p.attributes.JOINTS_0; delete p.attributes.WEIGHTS_0; delete p.attributes._JAW; }
  // the old joints carry no meshes: leave them as empty nodes out of the scene
  for (const sc of json.scenes || []) sc.nodes = (sc.nodes || []).filter(i => !joints.has(i) && json.nodes[i]?.name !== 'rig_root');
  for (const n of json.nodes || []) if (n.children) n.children = n.children.filter(c => !joints.has(c) || json.nodes[c].mesh != null);
  return joints.size;
}
export async function standUp(bytes, { title = '', flip = false, pitch = 80 } = {}) {
  const t0 = Date.now(), out = o => ({ changed: false, done: [], checks: [], ...o });
  let doc = await readGLB(Buffer.from(bytes));
  const hadRig = !!(doc.json.skins?.length || doc.json.animations?.length);
  if (hadRig) { stripRig(doc); doc = await readGLB(writeGLB(doc)); }
  if (!doc.parts.length) return out({ notDone: [{ step: 'Make it a character', text: 'Make it a character', reason: 'This file has no shapes to stand up.' }] });
  const P = allPoints(doc, 120000), box = boxOf(P);
  if (box.size[1] > 1.3 * Math.max(box.size[0], box.size[2])) return out({ notDone: [{ step: 'Make it a character', text: 'Make it a character', reason: 'This model already stands upright. Use Rig it to give it person moves. Nothing was changed.' }] });
  const sk = quadSkeleton(doc, P, box, flip);
  if (sk.refuse || sk.kind !== 'quadruped') return out({ notDone: [{ step: 'Make it a character', text: 'Make it a character', reason: (sk.refuse || 'This does not look like a four-legged animal.') + ' Nothing was changed.' }] });
  const { F, U } = sk.fr, side = norm(cross(U, F)), up = qaa(cross(F, U), pitch);
  // the pose, as each bone's turn in the world (bones not named follow their parent)
  const G = { hips: up, chest: up, neck: qaa(cross(F, U), pitch * .3), head: Q0 };
  if (sk.J.tail1) { G.tail1 = qaa(cross(F, U), 20); G.tail2 = qaa(cross(F, U), 35); }
  for (const k of LEGS) {
    if (k[0] === 'R') { G['leg' + k] = Q0; continue; }
    const s = (dot(sub(sk.J['leg' + k], sk.fr.c), side) >= dot(sub(sk.J.chest, sk.fr.c), side)) ? side : mulS(side, -1);
    G['leg' + k] = qaa(cross(mulS(U, -1), s), 14);   // arms hang down and a little out from the body
    G['leg' + k + '_knee'] = qmul(qaa(cross(F, U), -12), G['leg' + k]);   // elbows bend forward a touch
  }
  for (const b of sk.bones) if (!G[b]) { const p = sk.parent[b]; G[b] = p ? G[p] || Q0 : Q0; }
  let W = fk(sk, G);
  // back feet back on the ground, and the hips over them
  const feet = ['legRL_ankle', 'legRR_ankle'], h = f => dot(sub(f, sk.fr.c), U);
  const drop = Math.min(...feet.map(f => h(sk.J[f]))) - Math.min(...feet.map(f => h(W[f])));
  const slide = dot(sub(mulS(add(sk.J.legRL_ankle, sk.J.legRR_ankle), .5), mulS(add(W.legRL_ankle, W.legRR_ankle), .5)), F);
  W = Object.fromEntries(Object.entries(W).map(([b, v]) => [b, add(add(v, mulS(U, drop)), mulS(F, slide))]));
  // bake: every point moves with its bones (the weights Rig it would give them)
  const Gi = gridIndex(sk.P, .04 * sk.H), B = sk.bones;
  let pts = 0;
  for (const pt of doc.parts) for (const pr of pt.prims) {
    const { joints, weights } = primWeights(sk, pr, Gi, .04 * sk.H), nv = pr.pos.length / 3;
    const pos = new Float64Array(pr.pos.length), nor = pr.nor ? new Float64Array(pr.nor.length) : null;
    for (let i = 0; i < nv; i++) {
      const v = [pr.pos[i * 3], pr.pos[i * 3 + 1], pr.pos[i * 3 + 2]]; let o = [0, 0, 0], on = [0, 0, 0];
      for (let k = 0; k < 4; k++) { const w = weights[i * 4 + k]; if (!w) continue; const b = B[joints[i * 4 + k]];
        o = add(o, mulS(add(W[b], qrot(G[b], sub(v, sk.J[b]))), w));
        if (nor) on = add(on, mulS(qrot(G[b], [pr.nor[i * 3], pr.nor[i * 3 + 1], pr.nor[i * 3 + 2]]), w)); }
      pos.set(o, i * 3); if (nor) nor.set(norm(on), i * 3);
    }
    pr.pos = pos; if (nor) pr.nor = nor; pts += nv;
  }
  // write the stood-up shape (points in model space, like Rig it's skinned pieces) and rig it as a person
  const { json } = doc, acc = adder(doc), sc = json.scenes[json.scene || 0], newNodes = [];
  for (const pt of doc.parts) {
    const old = json.meshes[pt.mesh], prims = pt.prims.map(pr => { const q = JSON.parse(JSON.stringify(old.primitives[pr.k])); delete q.targets; delete q.attributes.TANGENT;
      q.attributes.POSITION = acc(Float32Array.from(pr.pos), 'VEC3', 5126, { target: 34962, minmax: true });
      if (pr.nor) q.attributes.NORMAL = acc(Float32Array.from(pr.nor), 'VEC3', 5126, { target: 34962 }); else delete q.attributes.NORMAL; return q; });
    json.meshes.push({ name: (old.name || pt.name) + '_standing', primitives: prims, ...(old.extras ? { extras: old.extras } : {}) });
    newNodes.push(json.nodes.length); json.nodes.push({ name: pt.name, mesh: json.meshes.length - 1 });
    if (pt.node >= 0) delete json.nodes[pt.node].mesh;
  }
  sc.nodes = [...sc.nodes, ...newNodes]; prune(json);
  const stood = writeGLB(doc), r = await rigModel(stood, { title, as: 'humanoid', kind: 'character' });
  if (!r.changed) return out({ notDone: [{ step: 'Make it a character', text: 'Make it a character', reason: 'It stood up, but it could not be rigged as a person: ' + (r.notDone?.[0]?.reason || 'unknown reason') }] });
  const re = await readGLB(r.bytes), nb = boxOf(allPoints(re, 120000, true));
  r.done = [{ step: 'Make it a character', target: 'animal', result: `Stood up on its back legs (body turned up ${pitch}°, front legs as arms, head kept looking forward${sk.J.tail1 ? ', tail out behind' : ''}) and rigged as a person: ${r.bones.length} bones, moves ${r.clips.join(', ')}. ${hadRig ? 'Its four-legged moves were replaced; the original is kept as version 0.' : 'The original is kept as version 0.'} The dress room (Closet) now fits clothes, hats and glasses to it.` }];
  r.checks = r.checks.filter(c => c.name !== 'Shape at rest is unchanged');
  r.checks.unshift({ name: 'Stands on two legs', pass: nb.size[1] > Math.max(nb.size[0], nb.size[2]) * 1.05 && nb.size[1] > box.size[1] * 1.15, detail: `height ${box.size[1].toFixed(2)} → ${nb.size[1].toFixed(2)} (long side ${Math.max(box.size[0], box.size[2]).toFixed(2)} → ${Math.max(nb.size[0], nb.size[2]).toFixed(2)}), ${pts.toLocaleString('en-US')} points moved` });
  r.stood = true; r.seconds = (Date.now() - t0) / 1000; return r;
}
function sameBox(a, b) { const tol = 1e-3 * Math.max(...a.size); return [0, 1, 2].every(c => Math.abs(a.mn[c] - b.mn[c]) < tol && Math.abs(a.mx[c] - b.mx[c]) < tol); }
export { EditError };

