/* ModelForge animal rigs v2 (Master Animal Asset Library, 2026-11-29): reusable species-appropriate skeleton templates
   with IK feet, shoulder blade / hip helper bones, smooth skin weights and a clip library per body plan.

   Called by Rig it (host/rig.mjs rigModel) for every animal. Node standard library only, $0, nothing leaves the server.

   What is new against Rig it v1 (rig.mjs quadSkeleton + quadClips):
   - Legs have the real joints in the real places for how the animal stands (hooves, toes or whole foot): elbow and
     carpus in front, stifle (knee) and hock behind, plus a toe bone. Knees bend forward and hocks back, so a bear's
     hind knee no longer folds into its belly.
   - Shoulder blade (legFL_scap) and hip (legRL_pelvis) helper bones take part of each leg swing, and skin weights are
     diffused over the surface (not over a few mesh rings), so the shoulder rolls instead of creasing (Edgar: polar
     bear crease at the shoulders when running).
   - Feet are placed by IK: a planted foot stays planted while the body moves over it, and a walking clip moves its
     planted feet backwards at exactly the clip's ground speed (stored per clip, so a game moving the animal at that
     speed shows no foot sliding). The body lowers itself when a stride would overstretch a leg.
   - Joint limits per template (rig-templates.mjs); clips are clamped to them and the QC (rig-qc.mjs) checks them.
   - Snakes, fish, marine mammals, worms, insects, spiders, crabs and octopus get chain or many-leg templates. */
import { quadSkeleton, bipedSkeleton, flyerSkeleton, frameOf, local, toW, pct, mean, boxOf, adder, prune, accessorF } from './rig.mjs';
import { PLANS, STANCE, GAITS, limitOf, categoryOf, ONCE, speciesOf } from './rig-templates.mjs';

const FPS = 30;
/* ---------- vector and quaternion maths ([x, y, z, w]) ---------- */
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mulS = (a, s) => [a[0] * s, a[1] * s, a[2] * s], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = a => Math.hypot(a[0], a[1], a[2]), norm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const lerp = (a, b, t) => add(a, mulS(sub(b, a), t)), RAD = Math.PI / 180, Q0 = [0, 0, 0, 1];
const qaa = (ax, deg) => { const h = deg * RAD / 2, s = Math.sin(h), n = norm(ax); return [n[0] * s, n[1] * s, n[2] * s, Math.cos(h)]; };
function qmul(a, b) { const [ax, ay, az, aw] = a, [bx, by, bz, bw] = b; return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]; }
const qinv = q => [-q[0], -q[1], -q[2], q[3]];
function qrot(q, v) { const p = qmul(qmul(q, [v[0], v[1], v[2], 0]), qinv(q)); return [p[0], p[1], p[2]]; }
function qfrom(u, v) { u = norm(u); v = norm(v); const d = dot(u, v); if (d < -0.999999) { let ax = cross([1, 0, 0], u); if (len(ax) < 1e-6) ax = cross([0, 1, 0], u); return qaa(ax, 180); } const c = cross(u, v), q = [c[0], c[1], c[2], 1 + d], l = Math.hypot(...q); return q.map(x => x / l); }
const qn = q => { const l = Math.hypot(...q) || 1; return q.map(x => x / l); };
const qangle = q => 2 * Math.acos(Math.min(1, Math.abs(q[3]))) / RAD;
function slerp(a, b, t) { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]; if (d < 0) { b = b.map(x => -x); d = -d; } if (d > .9995) return qn(a.map((x, i) => x + (b[i] - x) * t)); const th = Math.acos(d), s = Math.sin(th); return a.map((x, i) => (x * Math.sin((1 - t) * th) + b[i] * Math.sin(t * th)) / s); }
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), ease = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }, frac = x => x - Math.floor(x);
const sgnAngle = (a, b, ax) => Math.atan2(dot(cross(norm(a), norm(b)), norm(ax)), dot(norm(a), norm(b))) / RAD;
const hold = (t, a, b, c, d) => t < a ? 0 : t < b ? ease((t - a) / (b - a)) : t < c ? 1 : t < d ? 1 - ease((t - c) / (d - c)) : 0;
const S1 = t => Math.sin(2 * Math.PI * t), C1 = t => Math.cos(2 * Math.PI * t);
const LEG4 = ['FL', 'FR', 'RL', 'RR'];

/* ================================================================== template choice */
export function chooseTemplate({ body = '', title = '', shape = '' } = {}) {
  const sp = speciesOf(title), b = String(body || '').toLowerCase();
  if (b && PLANS[b]) return { ...(sp || {}), plan: b, why: 'chosen on request' };
  if (sp) return { ...sp, why: `the title says ${sp.species}` };
  return { plan: shape === 'flyer' ? 'bird' : shape === 'biped' ? 'biped' : 'quadruped', stance: 'digitigrade', why: 'from the shape' };
}

/* ================================================================== four-legged skeleton (mammal, primate, reptile) */
function quadV2(P, box, flip, tpl, notes) {
  const base = quadSkeleton(null, P, box, flip, 0);
  if (base.refuse || base.kind !== 'quadruped') return base;
  const { fr, H, L, region, belly, zone, rc } = base, J0 = base.J, n = region.length;
  const { A, Y, Fz } = local(P, fr), W3 = (a, y, f) => toW(fr, a, y, f), loc = p => [dot(sub(p, fr.c), fr.L), dot(sub(p, fr.c), fr.U), dot(sub(p, fr.c), fr.F)];
  const st = STANCE[tpl.stance] || STANCE.digitigrade, J = {}, legs = [];
  const backAt = f => { const ys = []; for (let i = 0; i < n; i++) if (Math.abs(Fz[i] - f) < .05 * L && region[i] === 0) ys.push(Y[i]); return ys.length ? pct(ys, .96) : H; };
  // spine
  J.hips = J0.hips; J.chest = J0.chest; J.spine = lerp(J0.hips, J0.chest, .5); { const l = loc(J.spine); J.spine = W3(rc, (belly + backAt(l[2])) / 2, l[2]); }
  J.neck = J0.neck; J.head = J0.head; J._nose = J0._nose;
  const neckLen = len(sub(J.head, J.neck)), longNeck = neckLen > .14 * L;
  if (longNeck) J.neck2 = lerp(J.neck, J.head, .5);
  // tail: a chain through the middle of the tail points, more bones for a long tail
  const tailB = [];
  if (J0.tail1) {
    const ix = []; for (let i = 0; i < n; i++) if (region[i] === 6) ix.push(i);
    const f0 = loc(J0.tail1)[2], f1 = loc(J0._tailtip)[2], NB = 10, pts = [J0.tail1];
    for (let b = 1; b <= NB; b++) { const lo = f0 + (f1 - f0) * (b - .5) / NB, hi = f0 + (f1 - f0) * (b + .5) / NB, sel = ix.filter(i => (Fz[i] - lo) * (Fz[i] - hi) <= 0); if (sel.length > 4) pts.push(W3(mean(sel.map(i => A[i])), mean(sel.map(i => Y[i])), mean(sel.map(i => Fz[i])))); }
    pts.push(J0._tailtip);
    const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + len(sub(pts[i], pts[i - 1])));
    const tot = cum[cum.length - 1], nb = tot > .28 * L ? 5 : tot > .12 * L ? 4 : 3, at = s => { let i = 1; while (i < cum.length - 1 && cum[i] < s) i++; const u = (s - cum[i - 1]) / ((cum[i] - cum[i - 1]) || 1); return lerp(pts[i - 1], pts[i], clamp(u, 0, 1)); };
    for (let k = 0; k < nb; k++) { J['tail' + (k + 1)] = at(tot * k / nb); tailB.push('tail' + (k + 1)); }
    J._tailtip = J0._tailtip;
  }
  // legs: joints at the anatomical heights for this stance, through the middle of the leg
  for (const [k, rg] of [['FL', 1], ['FR', 2], ['RL', 3], ['RR', 4]]) {
    const front = k[0] === 'F', s = front ? st.F : st.R, leg = []; for (let i = 0; i < n; i++) if (region[i] === rg) leg.push(i);
    const band = (y, d) => { const ix = leg.filter(i => Math.abs(Y[i] - y) < d); return ix.length > 5 ? [mean(ix.map(i => A[i])), y, mean(ix.map(i => Fz[i]))] : null; };
    const top = band(belly - .03 * H, .04 * H) || band(belly * .8, .06 * H) || loc(J0['leg' + k + '_knee']);
    const foot = leg.filter(i => Y[i] < Math.max(.06 * belly, .02 * H)), tipF = foot.length ? pct(foot.map(i => Fz[i]), .97) : top[2] + .03 * L;
    const footA = foot.length ? mean(foot.map(i => A[i])) : top[0], heelF = foot.length ? pct(foot.map(i => Fz[i]), .08) : top[2];
    const at = y => band(y, .035 * H) || [top[0], y, top[2]];
    let j1 = s.j1 * belly <= belly - .02 * H ? at(s.j1 * belly) : [top[0] + (rc - top[0]) * .05, s.j1 * belly, top[2]];
    let j2 = at(s.j2 * belly), j3 = at(s.j3 * belly);
    if (tpl.stance === 'plantigrade' || tpl.stance === 'graviportal' || (tpl.stance === 'sprawl')) { // whole foot on the ground: ankle over the heel, ball forward
      j2 = [footA, s.j2 * belly, heelF + .25 * (tipF - heelF)]; j3 = [footA, s.j3 * belly, heelF + .72 * (tipF - heelF)];
    }
    const tip = [footA, 0, Math.max(tipF, j3[2] + .01 * L)];
    const back = backAt(top[2]), sh = [rc + (top[0] - rc) * .82, belly + (front ? .42 : .5) * (back - belly), j1[2] + (front ? .02 : -.02) * L];
    const blade = [rc + (top[0] - rc) * .5, back - .14 * (back - belly), sh[2] + (front ? -.07 : .05) * L];
    const nm = 'leg' + k, helper = front ? nm + '_scap' : nm + '_pelvis';
    J[helper] = W3(...blade); J[nm] = W3(...sh); J[nm + '_knee'] = W3(...j1); J[nm + '_ankle'] = W3(...j2); J[nm + '_toe'] = W3(...j3); J['_tip' + k] = W3(...tip);
    legs.push({ k, front, helper, bones: [helper, nm, nm + '_knee', nm + '_ankle', nm + '_toe'], parent: front ? 'chest' : 'hips', tipJ: '_tip' + k, region: rg,
      defPole: front ? mulS(fr.F, -1) : fr.F, kappa: front ? .38 : .22 });
  }
  const bones = ['hips', 'spine', 'chest', 'neck', ...(longNeck ? ['neck2'] : []), 'head', ...tailB, ...legs.flatMap(l => l.bones)];
  const parent = { spine: 'hips', chest: 'spine', neck: 'chest', neck2: 'neck', head: longNeck ? 'neck2' : 'neck' };
  tailB.forEach((b, i) => parent[b] = i ? tailB[i - 1] : 'hips');
  for (const l of legs) { const [h, u, k1, a, t] = l.bones; Object.assign(parent, { [h]: l.parent, [u]: h, [k1]: u, [a]: k1, [t]: a }); }
  const seg = { hips: ['hips', 'spine'], spine: ['spine', 'chest'], chest: ['chest', 'neck'], neck: ['neck', longNeck ? 'neck2' : 'head'], ...(longNeck ? { neck2: ['neck2', 'head'] } : {}), head: ['head', '_nose'] };
  tailB.forEach((b, i) => seg[b] = [b, tailB[i + 1] || '_tailtip']);
  for (const l of legs) { const [h, u, k1, a, t] = l.bones; Object.assign(seg, { [h]: [h, u], [u]: [u, k1], [k1]: [k1, a], [a]: [a, t], [t]: [t, l.tipJ] }); }
  // which bones each body region may follow
  const sideOf = a => a >= rc ? 'L' : 'R', fF = (zone.F[0] + zone.F[1]) / 2, fR = (zone.R[0] + zone.R[1]) / 2;
  const allow = (rg, p) => {
    if (rg >= 1 && rg <= 4) { const l = legs[rg - 1]; return [l.parent, ...l.bones]; }
    if (rg === 5) return ['chest', 'neck', 'neck2', 'head'];
    if (rg === 6) return ['hips', ...tailB];
    const [a, y, f] = loc(p), s = sideOf(a), list = ['hips', 'spine', 'chest', 'neck'];
    if (tailB.length && f < zone.R[0]) list.push('tail1');
    if (Math.abs(f - fF) < .2 * L) list.push('legF' + s + '_scap', 'legF' + s); if (Math.abs(f - fR) < .2 * L) list.push('legR' + s + '_pelvis', 'legR' + s);
    return list;
  };
  // blending strength: wide around the shoulders and hips (where legs meet the body), narrow down the legs
  const roots = legs.map(l => [J[l.helper], J['leg' + l.k], J['leg' + l.k + '_knee']]);
  const blend = p => { let c = .12; for (const [b, s0, k1] of roots) { const d = Math.min(segD(p, b, s0), segD(p, s0, k1) * 1.6); c = Math.max(c, .5 * (1 - ease((d - .06 * H) / (.16 * H)))); } return c; };
  return { kind: 'quadruped', plan: tpl.plan, fr, H, L, J, bones, parent, seg, region, P, notes: [...base.notes, ...notes], facing: base.facing, rc, belly, zone, legs, tail: tailB, allow, blend,
    neckBones: longNeck ? ['neck', 'neck2'] : ['neck'], extra: { length_m: +L.toFixed(3), belly: +(belly / H).toFixed(3), stance: tpl.stance } };
}
const segD = (p, a, b) => { const ab = sub(b, a), t = clamp(dot(sub(p, a), ab) / (dot(ab, ab) || 1), 0, 1); return len(sub(p, add(a, mulS(ab, t)))); };

/* two-legged, level body (theropods, ostrich, kangaroo): rig.mjs finds it; add toe bones, pelvis helpers, more tail */
function bipedV2(P, box, flip, tpl, notes) {
  const base = quadSkeleton(null, P, box, flip, 2);
  if (base.refuse) return base;
  const { fr, H, L, region, belly, rc } = base, J0 = base.J, J = { ...J0 }, n = region.length;
  const { A, Y, Fz } = local(P, fr), W3 = (a, y, f) => toW(fr, a, y, f), loc = p => [dot(sub(p, fr.c), fr.L), dot(sub(p, fr.c), fr.U), dot(sub(p, fr.c), fr.F)];
  const st = STANCE.digitigrade.R, legs = [];
  J.spine = lerp(J0.hips, J0.chest, .5);
  for (const [k, rg] of [['RL', 3], ['RR', 4]]) {
    const leg = []; for (let i = 0; i < n; i++) if (region[i] === rg) leg.push(i);
    const band = (y, d) => { const ix = leg.filter(i => Math.abs(Y[i] - y) < d); return ix.length > 5 ? [mean(ix.map(i => A[i])), y, mean(ix.map(i => Fz[i]))] : null; };
    const top = band(belly - .03 * H, .04 * H) || loc(J0['leg' + k + '_knee']);
    const foot = leg.filter(i => Y[i] < .05 * belly), tipF = foot.length ? pct(foot.map(i => Fz[i]), .97) : top[2] + .05 * L, footA = foot.length ? mean(foot.map(i => A[i])) : top[0];
    const at = y => band(y, .035 * H) || [top[0], y, top[2]];
    const j1 = [top[0], st.j1 * belly * .92, top[2] + .02 * L], j2 = at(st.j2 * belly), j3 = at(st.j3 * belly), tip = [footA, 0, Math.max(tipF, j3[2] + .01 * L)];
    const hipJ = loc(J0['leg' + k]), sh = [rc + (top[0] - rc) * .8, hipJ[1], hipJ[2]], blade = [rc + (top[0] - rc) * .45, hipJ[1] + .4 * (H - hipJ[1]) * .5, hipJ[2] + .04 * L];
    const nm = 'leg' + k;
    J[nm + '_pelvis'] = W3(...blade); J[nm] = W3(...sh); J[nm + '_knee'] = W3(...j1); J[nm + '_ankle'] = W3(...j2); J[nm + '_toe'] = W3(...j3); J['_tip' + k] = W3(...tip);
    legs.push({ k, front: false, helper: nm + '_pelvis', bones: [nm + '_pelvis', nm, nm + '_knee', nm + '_ankle', nm + '_toe'], parent: 'hips', tipJ: '_tip' + k, region: rg, defPole: fr.F, kappa: .2 });
  }
  const tailB = J0.tail1 ? ['tail1', 'tail2', 'tail3'] : [];
  if (tailB.length) { const t0 = J0.tail1, tt = J0._tailtip; J.tail2 = lerp(t0, tt, .3); J.tail3 = lerp(t0, tt, .55); J.tail4 = lerp(t0, tt, .78); tailB.push('tail4'); }
  const bones = ['hips', 'spine', 'chest', 'neck', 'head', ...tailB, ...legs.flatMap(l => l.bones)];
  const parent = { spine: 'hips', chest: 'spine', neck: 'chest', head: 'neck' }; tailB.forEach((b, i) => parent[b] = i ? tailB[i - 1] : 'hips');
  for (const l of legs) { const [h, u, k1, a, t] = l.bones; Object.assign(parent, { [h]: 'hips', [u]: h, [k1]: u, [a]: k1, [t]: a }); }
  const seg = { hips: ['hips', 'spine'], spine: ['spine', 'chest'], chest: ['chest', 'neck'], neck: ['neck', 'head'], head: ['head', '_nose'] };
  tailB.forEach((b, i) => seg[b] = [b, tailB[i + 1] || '_tailtip']);
  for (const l of legs) { const [h, u, k1, a, t] = l.bones; Object.assign(seg, { [h]: [h, u], [u]: [u, k1], [k1]: [k1, a], [a]: [a, t], [t]: [t, l.tipJ] }); }
  const allow = (rg, p) => {
    if (rg === 3 || rg === 4) { const l = legs[rg - 3]; return ['hips', ...l.bones]; }
    if (rg === 5) return ['chest', 'neck', 'head']; if (rg === 6) return ['hips', ...tailB];
    const [a, y, f] = loc(p), s = a >= rc ? 'L' : 'R', list = ['hips', 'spine', 'chest', 'neck'];
    if (y < belly + .3 * (H - belly)) list.push('legR' + s + '_pelvis', 'legR' + s); if (tailB.length) list.push('tail1'); return list;
  };
  const roots = legs.map(l => [J[l.helper], J['leg' + l.k], J['leg' + l.k + '_knee']]);
  const blend = p => { let c = .12; for (const [b, s0, k1] of roots) { const d = Math.min(segD(p, b, s0), segD(p, s0, k1) * 1.6); c = Math.max(c, .5 * (1 - ease((d - .06 * H) / (.16 * H)))); } return c; };
  return { kind: 'biped', plan: 'biped', fr, H, L, J, bones, parent, seg, region, P, notes: [...base.notes, ...notes], facing: base.facing, rc, belly, zone: base.zone, legs, tail: tailB, allow, blend, neckBones: ['neck'],
    extra: { length_m: +L.toFixed(3), belly: +(belly / H).toFixed(3), legs: 2 } };
}

/* ================================================================== posing: forward kinematics, leg IK */
function fk(sk, G, off = [0, 0, 0]) {
  const W = {}, R = {};
  for (const b of sk.bones) { const p = sk.parent[b]; R[b] = G[b] || (p ? R[p] : Q0); W[b] = p ? add(W[p], qrot(R[p], sub(sk.J[b], sk.J[p]))) : add(sk.J[b], off); }
  return { W, R };
}
/* two-bone IK: root S, target A, lengths l1 l2, bend toward pole. Returns the middle joint and the reached end. */
function twoBone(S, A, l1, l2, pole) {
  let d = sub(A, S), dl = len(d); const u = norm(d), mx = (l1 + l2) * .9995, mn = Math.abs(l1 - l2) * 1.001 + 1e-6, miss = Math.max(0, dl - mx);
  dl = clamp(dl, mn, mx); const ca = clamp((l1 * l1 + dl * dl - l2 * l2) / (2 * l1 * dl), -1, 1), sa = Math.sqrt(1 - ca * ca);
  let pp = sub(pole, mulS(u, dot(pole, u))); if (len(pp) < 1e-6) pp = cross(u, [0, 0, 1]); pp = norm(pp);
  return { K: add(S, add(mulS(u, l1 * ca), mulS(pp, l1 * sa))), A: add(S, mulS(u, dl)), miss };
}
function legSetup(sk) {
  for (const l of sk.legs) {
    const [h, u, k1, a, t] = l.bones, J = sk.J, S0 = J[h], S = J[u], K = J[k1], An = J[a], B = J[t], T = J[l.tipJ];
    l.len = { scap: len(sub(S, S0)), up: len(sub(K, S)), low: len(sub(An, K)), meta: len(sub(B, An)), toe: len(sub(T, B)) };
    l.dir = { up: norm(sub(K, S)), low: norm(sub(An, K)), meta: norm(sub(B, An)), toe: norm(sub(T, B)) };
    const ax = norm(sub(An, S)), off = sub(K, add(S, mulS(ax, dot(sub(K, S), ax))));
    l.pole = len(off) > .04 * (l.len.up + l.len.low) ? norm(off) : l.defPole;
    l.legLen = l.len.up + l.len.low + l.len.meta; l.restTip = T; l.restReach = len(sub(An, S));
  }
}
/* place one leg: tip target T (world), metapodial pitch mu and toe pitch tau (degrees about the left axis, + flexes) */
function placeLeg(sk, G, W, l, T, mu = 0, tau = 0, spread = 0) {
  const { L: Lw } = sk.fr, [h, u, k1, a, t] = l.bones, Gp = G[l.parent] || Q0;
  const dToe = qrot(qaa(Lw, tau), l.dir.toe), B = sub(T, mulS(dToe, l.len.toe));
  const dMeta = qrot(qaa(Lw, mu), l.dir.meta); let A = sub(B, mulS(dMeta, l.len.meta));
  const S0 = W[h], Lc = qrot(Gp, Lw), pole0 = qrot(Gp, l.pole), restUp = qrot(Gp, l.dir.up);
  let Gs = Gp, r = null;
  for (let it = 0; it < 3; it++) {
    const S = add(S0, qrot(Gs, sub(sk.J[u], sk.J[h])));
    r = twoBone(S, A, l.len.up, l.len.low, pole0);
    const swing = clamp(sgnAngle(restUp, sub(r.K, S), Lc), -80, 80);
    Gs = qmul(qaa(Lc, l.kappa * swing), Gp);
    r.S = S;
  }
  G[h] = Gs;
  G[u] = qmul(qfrom(qrot(Gs, l.dir.up), sub(r.K, r.S)), Gs);
  G[k1] = qmul(qfrom(qrot(G[u], l.dir.low), sub(r.A, r.K)), G[u]);
  const Bp = add(r.A, mulS(dMeta, l.len.meta));
  G[a] = qmul(qfrom(qrot(G[k1], l.dir.meta), dMeta), G[k1]);
  G[t] = qmul(qfrom(qrot(G[a], l.dir.toe), sub(T, Bp)), G[a]);
  return r.miss;
}
/* how far the body must come down for every planted leg to reach its target */
function reachDrop(sk, G, W, l, T, mu, tau) {
  const Lw = sk.fr.L, U = sk.fr.U, B = sub(T, mulS(qrot(qaa(Lw, tau), l.dir.toe), l.len.toe)), A = sub(B, mulS(qrot(qaa(Lw, mu), l.dir.meta), l.len.meta));
  const S = add(W[l.bones[0]], qrot(G[l.parent] || Q0, sub(sk.J[l.bones[1]], sk.J[l.bones[0]]))), R = (l.len.up + l.len.low) * .985, d = sub(A, S);
  const h = dot(d, U), side = len(sub(d, mulS(U, h))); if (side >= R) return 0; const need = -Math.sqrt(R * R - side * side); // h must be >= need (A below S by at most R)
  return h < need ? need - h : 0; // positive: lower the body by this much
}

/* ================================================================== clip library */
/* gait timing for one foot: x along forward (+ ahead), y lift, mu / tau (foot flex) */
function footCycle(g, k, t, S, lift, st) {
  const ph = frac(t + (g.phase[k] || 0)), d = g.duty, heel = st.heel || 15;
  if (ph < d) { const s = ph / d; return { x: S / 2 - S * s, y: 0, mu: heel * ease((s - .7) / .3), tau: 0, plant: true }; }
  const u = (ph - d) / (1 - d), up = Math.sin(Math.PI * u);
  return { x: -S / 2 + S * ease(u), y: lift * Math.pow(up, .8), mu: heel * (1 - u) * (1 - u) + 45 * up, tau: 25 * up, plant: false };
}
export function buildClips(sk, tpl) {
  legSetup(sk);
  const { fr, H, L, J } = sk, U = fr.U, Lw = fr.L, F = fr.F, legs = sk.legs, st = STANCE[tpl.stance] || STANCE.digitigrade;
  const legLen = Math.min(...legs.map(l => l.legLen)), hipH = Math.min(...legs.map(l => dot(sub(J[l.bones[1]], fr.c), U)));
  const hasJaw = sk.bones.includes('jaw'), tailB = sk.tail || [], neckB = sk.neckBones || ['neck'];
  /* body: world rotations of the trunk. pitch + = nose down, roll + = left side down, yaw + = turn left; flex + arches the back (hips and chest bend down at the ends) */
  const body = (G, { pitch = 0, roll = 0, yaw = 0, flex = 0, bend = 0 } = {}) => {
    const base = qmul(qaa(U, yaw), qmul(qaa(F, roll), qaa(Lw, pitch)));
    G.hips = qmul(qaa(U, -bend), qmul(base, qaa(Lw, -flex))); G.spine = qmul(base, Q0); G.chest = qmul(qaa(U, bend), qmul(base, qaa(Lw, flex)));
  };
  const neck = (G, nod = 0, turn = 0, tilt = 0) => { let p = G.chest; const nb = [...neckB, 'head'], k = 1 / nb.length;
    for (const b of nb) { p = qmul(p, qmul(qaa(U, turn * k), qmul(qaa(F, tilt * k), qaa(Lw, nod * k)))); G[b] = p; } };
  const tail = (G, t, sway = 0, lift = 0, lag = .12) => { let p = G.hips; tailB.forEach((b, i) => { const s = sway * Math.sin(2 * Math.PI * (t - lag * i)) * (1 + .25 * i); p = qmul(p, qmul(qaa(U, s), qaa(Lw, -lift * (i ? .5 : 1)))); G[b] = p; }); };
  const tailPose = (G, sway = 0, lift = 0) => { let p = G.hips; tailB.forEach((b, i) => { p = qmul(p, qmul(qaa(U, sway / tailB.length * (1 + .3 * i)), qaa(Lw, -lift / tailB.length))); G[b] = p; }); };
  const jaw = (G, deg) => { if (hasJaw) G.jaw = qmul(G.head || Q0, qaa(Lw, deg)); };
  const gape = sk.gape || 28;
  /* feet: targets relative to each foot's rest tip; planted: true = stays on the ground; free = follows the body */
  const feet = (G, off, spec, { crouch = true } = {}) => {
    let { W } = fk(sk, G, off), drop = 0;
    const tg = legs.map(l => { const s = spec[l.k] || {}; let T = add(l.restTip, add(mulS(F, s.x || 0), add(mulS(U, s.y || 0), mulS(Lw, (s.z || 0) * (l.k[1] === 'L' ? 1 : -1)))));
      if (s.body) T = add(add(W[l.bones[1]], qrot(G[l.parent] || Q0, sub(l.restTip, J[l.bones[1]]))), add(mulS(F, s.x || 0), mulS(U, s.y || 0))); // free leg: relative to its shoulder
      if (s.at) T = s.at; return { l, T, mu: s.mu || 0, tau: s.tau || 0, plant: s.plant !== false && !s.body && !s.at }; });
    if (crouch) { for (const q of tg) if (q.plant) drop = Math.max(drop, reachDrop(sk, G, W, q.l, q.T, q.mu, q.tau)); if (drop > 0) { off = sub(off, mulS(U, drop)); ({ W } = fk(sk, G, off)); } }
    let miss = 0; for (const q of tg) miss = Math.max(miss, q.plant ? placeLeg(sk, G, W, q.l, q.T, q.mu, q.tau) : (placeLeg(sk, G, W, q.l, q.T, q.mu, q.tau), 0));
    return { off, drop, miss };
  };
  const stand = k => ({ x: 0, y: 0 });
  const allFeet = (f = stand) => Object.fromEntries(legs.map(l => [l.k, f(l.k)]));
  /* a gait clip: in place, feet planted move back at exactly `speed`; the game moves the animal at that speed */
  const gaitClip = (gName, opts = {}) => {
    const g = { ...GAITS[gName], ...(opts.g || {}) }, phases = g.phase, T = g.T * (opts.slow || 1);
    // stride limited by what the legs can reach with the body a little lower (6 % of leg length for a walk)
    const dropOK = (opts.drop ?? .07) * legLen;
    const room = Math.min(...legs.map(l => { const R = (l.len.up + l.len.low) * .985, v = l.restReach - dropOK; return 2 * Math.sqrt(Math.max(0, R * R - v * v)) + 1.2 * l.len.meta * Math.sin(st.heel * RAD); }));
    const S = Math.min(g.stride * legLen, Math.max(room, .25 * legLen)) * (opts.dir || 1), lift = g.lift * legLen;
    const fn = t => {
      const G = {}, u = 2 * Math.PI * t, b = opts.body ? opts.body(t, u) : {};
      body(G, b); neck(G, b.nod || 0, b.turn || 0); tail(G, t, b.tailSway ?? 6, b.tailLift ?? 0); jaw(G, b.jaw || 0);
      const spec = {}; for (const l of legs) { const c = footCycle({ ...g, phase: phases }, l.k, opts.dir < 0 ? 1 - t : t, Math.abs(S), lift, st); spec[l.k] = { x: opts.dir < 0 ? -c.x : c.x, y: c.y, mu: c.mu, tau: c.tau, plant: c.plant }; }
      let off = mulS(U, (b.bob || 0)); const r = feet(G, off, spec); return { G, off: r.off };
    };
    return [T, fn, { speed: +(S / (g.duty * T)).toFixed(3), gait: gName, ik: true, loop: true }];
  };
  const still = (bodyFn, footFn, dur = 3, info = {}) => [dur, t => { const G = {}, b = bodyFn(t, 2 * Math.PI * t) || {}; body(G, b); neck(G, b.nod || 0, b.turn || 0, b.tilt || 0);
    if (b.tailPose) tailPose(G, b.tailPose[0], b.tailPose[1]); else tail(G, t, b.tailSway ?? 4, b.tailLift ?? 0, .15); jaw(G, b.jaw || 0);
    if (b.G) b.G(G); const r = feet(G, mulS(U, b.bob || 0), footFn ? footFn(t) : allFeet(), { crouch: b.crouch !== false }); if (b.after) b.after(G, r.off); return { G, off: add(r.off, b.shift || [0, 0, 0]) }; }, { ik: true, loop: !info.once, ...info }];

  const clips = {};
  const isPrim = sk.plan === 'primate', isRep = sk.plan === 'reptile', biped = sk.kind === 'biped';
  const run = tpl.run || 'gallop';
  /* ---- movement ---- */
  clips.Idle = still((t, u) => ({ pitch: .6 * Math.sin(u), roll: .4 * Math.sin(u + 1), nod: 3 * Math.sin(u), turn: 6 * Math.sin(u + 1), tailSway: 5, bob: .004 * H * Math.sin(u) }), null, 4);
  clips.Look = still((t, u) => { const k = Math.sin(u); return { turn: 42 * Math.sign(k) * Math.pow(Math.abs(k), .5), nod: -6 - 4 * Math.cos(2 * u), tilt: 8 * k, tailSway: 4 }; }, null, 5);
  if (biped) {
    clips.Walk = gaitClip('bipedWalk', { body: (t, u) => ({ pitch: 1.5 * Math.sin(2 * u), roll: 3 * Math.sin(u), yaw: 4 * Math.sin(u), nod: 4 * Math.sin(2 * u), turn: -5 * Math.sin(u), tailSway: -9 }) });
    clips.Run = gaitClip('bipedRun', { drop: .1, body: (t, u) => ({ pitch: 8 + 3 * Math.sin(2 * u), roll: 2 * Math.sin(u), yaw: 3 * Math.sin(u), nod: -10, tailSway: -7, tailLift: -6, bob: .03 * legLen * Math.max(0, Math.sin(2 * u)) }) });
  } else if (isRep) {
    // reptiles: the spine swings side to side with the legs (lateral undulation) and the tail follows in a travelling wave
    clips.Walk = gaitClip('sprawlWalk', { body: (t, u) => ({ bend: 9 * Math.sin(u), yaw: 2 * Math.sin(u), turn: -7 * Math.sin(u), tailSway: 10 }) });
    clips.HighWalk = gaitClip('sprawlWalk', { drop: .02, g: { T: 1.0, stride: .8 }, body: (t, u) => ({ bend: 6 * Math.sin(u), turn: -5 * Math.sin(u), tailSway: 7, bob: .03 * legLen }) });
    clips.Run = gaitClip('trot', { drop: .08, body: (t, u) => ({ bend: 12 * Math.sin(u), turn: -9 * Math.sin(u), tailSway: 12 }) });
  } else {
    clips.Walk = gaitClip(isPrim ? 'walkDiag' : tpl.run === 'amble' ? 'walk' : 'walk', { body: (t, u) => ({ pitch: .8 * Math.sin(2 * u), roll: 1.5 * Math.sin(u), yaw: 2 * Math.sin(u), nod: 3 * Math.sin(2 * u + .5), turn: -2.5 * Math.sin(u), tailSway: 7 }) });
    if (!isPrim) clips.Trot = gaitClip(tpl.run === 'amble' ? 'amble' : 'trot', { body: (t, u) => ({ pitch: .5 * Math.sin(2 * u), roll: 1 * Math.sin(u), nod: -4 + 2 * Math.sin(2 * u), tailSway: 5, bob: .012 * legLen * Math.cos(2 * u) }) });
    const flexAmp = run === 'bound' ? 9 : run === 'amble' ? 0 : 5;
    clips.Run = gaitClip(run === 'amble' ? 'amble' : run, { drop: .1, g: run === 'amble' ? { T: .8, stride: .8 } : {}, body: (t, u) => ({ pitch: 3 * Math.sin(u + .6), flex: flexAmp * Math.sin(u), nod: -8 + 4 * Math.sin(u + 2), tailSway: 3, tailLift: -8, bob: (run === 'amble' ? .01 : .045) * legLen * Math.max(0, Math.sin(u - .4)) }) });
    if (!isPrim) clips.Backup = gaitClip('walk', { dir: -1, slow: 1.3, body: (t, u) => ({ nod: 6, roll: 1.2 * Math.sin(u), tailSway: 4 }) });
  }
  /* ---- resting ---- */
  const bodyWidth = (() => { let a = Infinity, b = -Infinity; for (let i = 0; i < sk.P.length; i += 3) { const x = dot(sub([sk.P[i], sk.P[i + 1], sk.P[i + 2]], fr.c), Lw); if (x < a) a = x; if (x > b) b = x; } return b - a; })();
  const front = legs.filter(l => l.front), hind = legs.filter(l => !l.front);
  if (!biped) {
    // sitting: rump down, front legs straight, hind legs folded with the hocks on the ground
    const sitPitch = isPrim ? -62 : isRep ? -14 : -34, sitDrop = (isPrim ? .62 : isRep ? .25 : .5) * hipH;
    const sitFeet = () => Object.fromEntries(legs.map(l => [l.k, l.front ? (isPrim ? { x: .28 * legLen, y: .12 * legLen, body: false, mu: 30 } : { x: -.06 * legLen }) : { x: isPrim ? .3 * legLen : .1 * legLen, mu: isPrim ? 0 : 82, tau: isPrim ? 0 : -20 }]));
    clips.Sit = still((t, u) => ({ pitch: sitPitch + .8 * Math.sin(u), nod: -sitPitch * .55 + 2 * Math.sin(u), turn: 8 * Math.sin(u + 1), bob: -sitDrop, tailPose: [6 * Math.sin(u), 25], crouch: false }), sitFeet, 4);
    // lying: belly on the ground, front legs forward, hind legs folded under
    const layDrop = Math.max(0, sk.belly - .04 * H), layFeet = () => Object.fromEntries(legs.map(l => [l.k, l.front ? { x: .38 * legLen, mu: isRep ? 0 : -70, tau: 10 } : { x: .2 * legLen, z: .08 * legLen, mu: isRep ? 0 : 85, tau: -15 }]));
    clips.Lay = still((t, u) => ({ pitch: 0, nod: 4 + 1.5 * Math.sin(u), turn: 10 * Math.sin(u + 1), bob: -layDrop, tailPose: [12, 4], crouch: false }), layFeet, 4);
    clips.Sleep = still((t, u) => ({ pitch: 0, roll: 1 * Math.sin(u), nod: 26, turn: 18, tilt: 10, bob: -layDrop + .006 * H * Math.sin(u), tailPose: [26, 6], crouch: false, jaw: 0 }), layFeet, 5);
    clips.GetUp = still((t, u) => { const k = 1 - ease((t - .1) / .7); return { nod: 4 * k, bob: -layDrop * k, tailPose: [12 * k, 4 * k], crouch: false }; }, t => { const k = 1 - ease((t - .1) / .7); return Object.fromEntries(legs.map(l => [l.k, l.front ? { x: .38 * legLen * k, mu: (isRep ? 0 : -70) * k, tau: 10 * k } : { x: .2 * legLen * k, z: .08 * legLen * k, mu: (isRep ? 0 : 85) * k, tau: -15 * k }])); }, 2.4, { once: true });
  } else {
    clips.Sit = still((t, u) => ({ pitch: -6, nod: 8 + 2 * Math.sin(u), turn: 10 * Math.sin(u + 1), bob: -.45 * hipH, tailPose: [4, -4], crouch: false }), () => Object.fromEntries(legs.map(l => [l.k, { x: .12 * legLen, mu: 75, tau: -15 }])), 4);
    clips.Lay = still((t, u) => ({ pitch: 0, nod: 4 + 2 * Math.sin(u), turn: 10 * Math.sin(u + 1), bob: -(sk.belly - .04 * H), tailPose: [10, -2], crouch: false }), () => Object.fromEntries(legs.map(l => [l.k, { x: .2 * legLen, mu: 85, tau: -15 }])), 4);
  }
  /* ---- behaviour ---- */
  const neckDown = isRep ? 10 : biped ? 42 : 62;
  clips.Eat = still((t, u) => { const k = hold(t, .05, .25, .8, .95), chew = Math.max(0, Math.sin(2 * Math.PI * 6 * t)); return { pitch: 4 * k, nod: neckDown * k, turn: 6 * k * Math.sin(3 * u), jaw: k * (.1 + .5 * chew) * gape, tailSway: 4 }; }, () => allFeet(k => ({ x: 0 })), 5);
  if (!biped) {
    clips.Drink = still((t, u) => { const k = hold(t, .05, .25, .85, .97), lap = Math.max(0, Math.sin(2 * Math.PI * 9 * t)); return { pitch: 7 * k, nod: (neckDown + 8) * k, jaw: k * .25 * lap * gape, tailSway: 3 }; }, () => allFeet(k => ({ x: k[0] === 'F' ? -.08 * legLen : 0 })), 5);
    clips.Shake = still((t, u) => { const e = Math.sin(Math.PI * t); return { roll: 14 * e * Math.sin(2 * Math.PI * 6 * t), turn: 20 * e * Math.sin(2 * Math.PI * 6 * t + 1), tailSway: 12 * e }; }, null, 1.6);
    clips.Stretch = still((t, u) => { const k = hold(t, .1, .35, .7, .92); return { pitch: 16 * k, flex: -6 * k, nod: -14 * k, jaw: .5 * gape * hold(t, .35, .45, .6, .7), tailPose: [0, 25 * k] }; }, t => { const k = hold(t, .1, .35, .7, .92); return Object.fromEntries(legs.map(l => [l.k, l.front ? { x: .36 * legLen * k, mu: -55 * k } : { x: 0 }])); }, 4);
    clips.Yawn = still((t, u) => { const k = hold(t, .1, .35, .6, .85); return { nod: -24 * k, jaw: 1.2 * gape * k, tailSway: 3 }; }, null, 3);
    clips.Scratch = still((t, u) => { const k = hold(t, .08, .2, .82, .95), sc = Math.sin(2 * Math.PI * 7 * t); return { pitch: sitPitchFor(isPrim, isRep) * k, nod: 18 * k, tilt: -16 * k, bob: -.45 * hipH * k, crouch: false,
      G: G => {} }; }, t => { const k = hold(t, .08, .2, .82, .95), sc = Math.sin(2 * Math.PI * 7 * t); const hk = hind[0]?.k; return Object.fromEntries(legs.map(l => [l.k, l.k === hk ? { x: .55 * legLen * k, y: (.5 + .05 * sc) * legLen * k, z: .12 * legLen * k, mu: 40 * k, plant: k < .05 } : l.front ? { x: -.06 * legLen * k } : { x: .1 * legLen * k, mu: 82 * k, tau: -20 * k }])); }, 3);
    clips.Sniff = still((t, u) => ({ pitch: 3, nod: 40 + 6 * Math.sin(2 * u), turn: 30 * Math.sin(u), jaw: 0, tailSway: 6 }), null, 4);
  } else {
    clips.Sniff = still((t, u) => ({ pitch: 12, nod: 28 + 6 * Math.sin(2 * u), turn: 26 * Math.sin(u), tailSway: 5 }), null, 4);
  }
  /* ---- combat and defence ---- */
  clips.Attack = still((t, u) => { const wind = hold(t, .05, .3, .32, .4), hit = hold(t, .32, .42, .55, .8); return { pitch: 8 * wind - 6 * hit, nod: 10 * wind - 18 * hit, jaw: gape * 1.1 * hit, bob: -.08 * legLen * wind, shift: mulS(F, .12 * L * hit - .04 * L * wind), tailPose: [0, 10 * hit] }; },
    t => { const hit = hold(t, .32, .42, .55, .8), wind = hold(t, .05, .3, .32, .4); return Object.fromEntries(legs.map(l => [l.k, { x: (l.front ? .12 : .1) * L * hit - .04 * L * wind }])); }, 2.2);
  if (!biped && !isRep) {
    clips.Swipe = still((t, u) => { const k = hold(t, .1, .25, .75, .9), sw = hold(t, .35, .45, .5, .65); return { pitch: -7 * k, roll: -6 * k, nod: 6 * k, turn: 8 * k, jaw: .5 * gape * sw }; },
      t => { const k = hold(t, .1, .25, .75, .9), sw = hold(t, .35, .45, .5, .65), fr2 = front[1]?.k || front[0]?.k; return Object.fromEntries(legs.map(l => [l.k, l.k === fr2 ? { x: (.15 + .35 * sw) * legLen * k, y: (.45 - .3 * sw) * legLen * k, mu: 50 * k, tau: 30 * k, plant: k < .05 } : { x: 0 }])); }, 2.2);
    clips.Charge = gaitClip(run === 'amble' ? 'amble' : 'gallop', { drop: .12, body: (t, u) => ({ pitch: 6, flex: 3 * Math.sin(u), nod: 28, tailLift: -12, tailSway: 2, bob: .03 * legLen * Math.max(0, Math.sin(u - .4)) }) });
    // standing up on the hind legs (bears, horses), front paws in the air
    const rear = isPrim ? 70 : 55;
    clips.RearUp = still((t, u) => { const k = hold(t, .08, .32, .7, .92); return { pitch: -rear * k, nod: rear * .55 * k - 10 * k * Math.sin(4 * u), jaw: .8 * gape * hold(t, .35, .45, .6, .7), bob: -.05 * legLen * k, tailPose: [0, -10 * k], crouch: false }; },
      t => { const k = hold(t, .08, .32, .7, .92), paw = Math.sin(2 * Math.PI * 3 * t); return Object.fromEntries(legs.map(l => [l.k, l.front ? { body: k > .05, x: .25 * legLen * k, y: (.15 + .1 * paw * (l.k[1] === 'L' ? 1 : -1)) * legLen * k, mu: 40 * k, tau: 30 * k, plant: k <= .05 } : { x: -.05 * legLen * k, mu: 10 * k }])); }, 3);
    clips.Defend = still((t, u) => ({ pitch: 6, flex: -7, nod: 22 + 3 * Math.sin(2 * u), jaw: .45 * gape * (.6 + .4 * Math.sin(2 * u)), bob: -.12 * legLen, turn: 6 * Math.sin(u), tailPose: [0, -18] }), () => allFeet(k => ({ x: k[0] === 'F' ? .06 * legLen : -.04 * legLen })), 3);
  }
  if (isRep) {
    clips.Bask = still((t, u) => ({ nod: -4, jaw: .9 * gape, bob: -Math.max(0, sk.belly - .03 * H) + .003 * H * Math.sin(u), tailPose: [10, 0], crouch: false }), () => Object.fromEntries(legs.map(l => [l.k, { x: l.front ? .05 * legLen : -.1 * legLen, z: .1 * legLen, mu: l.front ? -40 : 30 }])), 5);
    clips.BellySlide = [1.4, t => { const G = {}, u = 2 * Math.PI * t; body(G, { bend: 14 * Math.sin(u) }); neck(G, -3, -10 * Math.sin(u)); tail(G, t, 16, 0, .1); jaw(G, 0);
      const r = feet(G, mulS(U, -Math.max(0, sk.belly - .03 * H)), Object.fromEntries(legs.map(l => [l.k, { body: true, x: -.35 * legLen, y: -.1 * legLen, mu: 40, tau: 20 }])), { crouch: false }); return { G, off: r.off }; }, { ik: true, loop: true, speed: +(.5 * L / 1.4).toFixed(3) }];
    clips.Lunge = still((t, u) => { const k = hold(t, .2, .3, .45, .7); return { pitch: -4 * k, nod: -14 * k, jaw: 1.3 * gape * hold(t, .2, .28, .38, .5), shift: mulS(F, .1 * L * k), tailPose: [0, 0] }; }, t => { const k = hold(t, .2, .3, .45, .7); return allFeet(() => ({ x: .1 * L * k })); }, 2);
    clips.Snap = still((t, u) => { const k = hold(t, .15, .25, .3, .5); return { turn: 35 * k, nod: -6 * k, jaw: gape * 1.2 * hold(t, .1, .2, .25, .32) }; }, null, 1.6);
    clips.Hiss = still((t, u) => ({ nod: -10, jaw: gape * (.9 + .1 * Math.sin(8 * u)), pitch: -4, bob: .03 * legLen, tailPose: [20 * Math.sin(u), 0] }), null, 3);
    // death roll: the whole body turns over about its length, legs tucked along the sides
    clips.DeathRoll = [1.2, t => { const G = {}, a = 360 * t; const base = qaa(F, a); G.hips = base; G.spine = base; G.chest = base; neck(G, 0, 0); tailPose(G, 0, 0); jaw(G, .1 * gape);
      const { W } = fk(sk, G, [0, 0, 0]); for (const l of legs) placeLeg(sk, G, W, l, add(W[l.bones[1]], qrot(base, add(sub(l.restTip, J[l.bones[1]]), mulS(F, (l.front ? -.25 : -.3) * legLen)))), 40, 20);
      const c = add(J.spine, [0, 0, 0]), lift = sub(c, qrot(base, sub(c, J.hips))); return { G, off: add(sub(lift, J.hips), mulS(U, -(sk.belly * .6))) }; }, { loop: true }];
  }
  if (isPrim) {
    // primates: sit upright on the haunches, stand up, beat the chest, threaten
    const up = (G, k, armL, armR) => { /* arms (front legs) as free limbs relative to their shoulders */ };
    const handAt = (k, x, y, z = 0) => ({ body: true, x: x * legLen, y: y * legLen, z, mu: 20, tau: 10 });
    clips.Stand = still((t, u) => ({ pitch: -72, nod: 60 + 3 * Math.sin(u), turn: 10 * Math.sin(u), bob: -.08 * legLen, crouch: false }), () => Object.fromEntries(legs.map(l => [l.k, l.front ? handAt(l.k, .05, .55) : { x: 0, mu: 5 }])), 4);
    clips.ChestBeat = still((t, u) => { const a = Math.sin(2 * Math.PI * 4 * t); return { pitch: -74, nod: 52, jaw: .7 * gape * Math.max(0, Math.sin(2 * Math.PI * 2 * t)), bob: -.08 * legLen, crouch: false }; },
      t => { const a = Math.sin(2 * Math.PI * 4 * t); return Object.fromEntries(legs.map(l => [l.k, l.front ? handAt(l.k, .55 + .12 * (l.k[1] === 'L' ? a : -a), .95, -.12 * legLen) : { x: 0, mu: 5 }])); }, 2.5);
    clips.Threat = still((t, u) => ({ pitch: -40, nod: 20 + 6 * Math.sin(3 * u), jaw: gape * (.8 + .2 * Math.sin(5 * u)), bob: -.05 * legLen, crouch: false }), t => Object.fromEntries(legs.map(l => [l.k, l.front ? handAt(l.k, .4, .7 + .1 * Math.sin(6 * Math.PI * t)) : { x: 0 }])), 3);
    clips.SitEat = still((t, u) => { const bite = hold(frac(t * 2), .2, .4, .5, .7); return { pitch: -62, nod: 30 + 8 * bite, jaw: .4 * gape * Math.max(0, Math.sin(2 * Math.PI * 8 * t)), bob: -.62 * hipH, crouch: false }; },
      t => { const bite = hold(frac(t * 2), .2, .4, .5, .7); return Object.fromEntries(legs.map(l => [l.k, l.front ? (l.k[1] === 'R' ? handAt(l.k, .3 + .45 * bite, .2 + .9 * bite) : { x: .28 * legLen, y: .12 * legLen, body: true, mu: 30 }) : { x: .3 * legLen }])); }, 4);
  }
  if (!isPrim && !isRep && !biped) {
    // jump: crouch, spring up, legs tucked, land and absorb
    clips.Jump = [1.6, t => { const G = {}, cr = hold(t, .02, .2, .22, .3) + hold(t, .62, .7, .72, .9) * .8, air = t > .28 && t < .66 ? Math.sin(Math.PI * (t - .28) / .38) : 0;
      body(G, { pitch: -10 * air + 6 * cr }); neck(G, -6 * air); tail(G, t, 2, -10 * air); jaw(G, 0);
      const off = mulS(U, -.14 * legLen * cr + .45 * legLen * air);
      const r = feet(G, off, Object.fromEntries(legs.map(l => [l.k, air > .02 ? { body: true, x: (l.front ? .15 : -.1) * legLen * air, y: .18 * legLen * air, mu: 50 * air, tau: 30 * air } : { x: 0 }])), { crouch: false }); return { G, off: r.off }; }, { once: true, ik: true }];
    // swim: body low in the water, legs paddle in circles
    clips.Swim = [1.1, t => { const G = {}, u = 2 * Math.PI * t; body(G, { pitch: -8 + 2 * Math.sin(2 * u) }); neck(G, -14, 4 * Math.sin(u)); tail(G, t, 10, 0); jaw(G, 0);
      const ph = { FL: 0, RR: 0, FR: .5, RL: .5 }, spec = {}; for (const l of legs) { const v = 2 * Math.PI * (t + ph[l.k]); spec[l.k] = { body: true, x: .22 * legLen * Math.cos(v), y: .14 * legLen * Math.sin(v) + .05 * legLen, mu: 30 + 25 * Math.sin(v), tau: 20 }; }
      const r = feet(G, [0, 0, 0], spec, { crouch: false }); return { G, off: r.off }; }, { ik: true, loop: true, speed: +(.35 * L / 1.1).toFixed(3) }];
  }
  /* ---- reactions ---- */
  clips.Flinch = still((t, u) => { const k = hold(t, .05, .12, .25, .8); return { pitch: -6 * k, roll: 5 * k, nod: -12 * k, turn: -25 * k, shift: mulS(F, -.04 * L * k), jaw: .3 * gape * k }; }, t => { const k = hold(t, .05, .12, .25, .8); return allFeet(() => ({ x: -.04 * L * k })); }, 1.4);
  clips.Death = [2.6, t => { const G = {}, k = ease((t - .05) / .55), roll = 88 * k; body(G, { roll }); neck(G, 25 * k, 10 * k, 0); tailPose(G, 8 * k, -6 * k); jaw(G, .35 * gape * k);
    const { W } = fk(sk, G, [0, 0, 0]); for (const l of legs) placeLeg(sk, G, W, l, add(W[l.bones[1]], qrot(G[l.parent], add(sub(l.restTip, J[l.bones[1]]), mulS(F, (l.front ? .08 : -.08) * legLen * k)))), 15 * k, 10 * k);
    // fall onto the side: the body's centre drops by its height minus half its width
    const c = J.spine, ch = dot(sub(c, fr.c), U), drop = Math.max(0, ch - bodyWidth * .5) * k; return { G, off: add(sub(add(c, mulS(U, 0)), qrot(G.spine, sub(c, J.hips))), sub(mulS(U, -drop), J.hips)) }; }, { once: true, loop: false }];
  /* ---- species specials ---- */
  const sp = new Set(tpl.specials || []);
  if (sp.has('Roar') || biped) clips.Roar = still((t, u) => { const k = hold(t, .05, .25, .7, .9), sh = 6 * k * Math.sin(2 * Math.PI * 7 * t); return { pitch: -4 * k, nod: -16 * k, turn: sh, jaw: 1.25 * gape * k, tailPose: [0, 8 * k] }; }, null, 3);
  if (sp.has('Howl')) clips.Howl = still((t, u) => { const k = hold(t, .1, .3, .8, .95); return { pitch: -34 * k, nod: -40 * k, jaw: .6 * gape * k, bob: -.5 * hipH * k, tailPose: [4, 25 * k], crouch: false }; }, t => { const k = hold(t, .1, .3, .8, .95); return Object.fromEntries(legs.map(l => [l.k, l.front ? { x: -.06 * legLen * k } : { x: .1 * legLen * k, mu: 82 * k, tau: -20 * k }])); }, 4);
  if (sp.has('Pounce')) clips.Pounce = [2.4, t => { const G = {}, cr = hold(t, .05, .3, .5, .55), wig = cr * 4 * Math.sin(2 * Math.PI * 8 * t), air = t > .5 && t < .78 ? Math.sin(Math.PI * (t - .5) / .28) : 0, land = hold(t, .76, .82, .9, 1);
    body(G, { pitch: 4 * cr - 12 * air + 8 * land, roll: 0 }); neck(G, 12 * cr - 10 * air); tail(G, t, 3 + wig, -6 * cr); jaw(G, .9 * gape * air);
    const off = add(mulS(U, -.2 * legLen * cr + .35 * legLen * air - .1 * legLen * land), mulS(F, .5 * L * ease((t - .5) / .3)));
    const r = feet(G, off, Object.fromEntries(legs.map(l => [l.k, air > .02 ? { body: true, x: (l.front ? .5 : -.25) * legLen * air, y: .1 * legLen * air, mu: 30 * air } : { x: t > .6 ? .5 * L : 0, mu: l.front ? 0 : 10 * cr }])), { crouch: false }); return { G, off: r.off }; }, { once: true, ik: true }];
  if (sp.has('Kick')) clips.Kick = still((t, u) => { const k = hold(t, .15, .3, .45, .65); return { pitch: 14 * k, nod: 20 * k, tailPose: [0, 30 * k] }; }, t => { const k = hold(t, .15, .3, .45, .65); return Object.fromEntries(legs.map(l => [l.k, l.front ? { x: 0 } : { body: true, x: -.55 * legLen * k, y: .35 * legLen * k, mu: -20 * k, plant: k < .05 }])); }, 1.8);
  if (sp.has('Browse')) clips.Browse = still((t, u) => { const k = hold(t, .05, .3, .8, .97), bite = t > .3 && t < .45 ? Math.sin(Math.PI * (t - .3) / .15) : 0, chew = t > .55 && t < .8 ? Math.max(0, Math.sin(2 * Math.PI * 5 * (t - .55) / .25)) : 0; return { pitch: -4 * k, nod: -38 * k, jaw: (bite * .9 + chew * .35) * gape }; }, null, 6);
  if (sp.has('Trumpet')) clips.Trumpet = still((t, u) => { const k = hold(t, .1, .3, .75, .92); return { pitch: -5 * k, nod: -30 * k, turn: 6 * k * Math.sin(3 * u), jaw: .5 * gape * k, tailPose: [0, 15 * k] }; }, null, 3);
  if (sp.has('Pronk')) clips.Pronk = [.9, t => { const G = {}, air = Math.max(0, Math.sin(2 * Math.PI * t)); body(G, { pitch: 0 }); neck(G, -4); tail(G, t, 0, 20); jaw(G, 0);
    const off = mulS(U, .35 * legLen * air); const r = feet(G, off, allFeet(() => air > .02 ? { body: true, x: 0, y: .02 * legLen, mu: 20 * air } : { x: 0 }), { crouch: false }); return { G, off: r.off }; }, { ik: true }];
  if (sp.has('TailSlap') && tailB.length) clips.TailSlap = still((t, u) => { const up = hold(t, .1, .35, .38, .45); return { pitch: 4 * up, nod: 10, tailPose: [0, 70 * up - 10 * hold(t, .45, .5, .6, .8)] }; }, null, 2);
  if (sp.has('TailWhip') && tailB.length) clips.TailWhip = still((t, u) => { const k = hold(t, .1, .3, .6, .9); return { turn: 20 * k, bend: -8 * k, tailPose: [-70 * Math.sin(Math.PI * k), 5] }; }, null, 2);
  if (sp.has('Hop') && !clips.Hop) clips.Hop = gaitClip(biped ? 'hop' : 'bound', { drop: .12, body: (t, u) => ({ pitch: 4 * Math.sin(u), nod: -6, tailSway: 0, tailLift: 10, bob: .12 * legLen * Math.max(0, Math.sin(u - .5)) }) });
  if (sp.has('Charge') && !clips.Charge) clips.Charge = gaitClip('gallop', { drop: .12, body: (t, u) => ({ pitch: 6, nod: 28, tailLift: -12 }) });
  if (hasJaw && !clips.Roar && !isPrim) clips.Roar = still((t, u) => { const k = hold(t, .05, .25, .7, .9), sh = 6 * k * Math.sin(2 * Math.PI * 7 * t); return { nod: -16 * k, turn: sh, jaw: 1.25 * gape * k }; }, null, 3);
  return clips;
}
const sitPitchFor = (isPrim, isRep) => isPrim ? -62 : isRep ? -14 : -34;

/* ================================================================== skin weights v2: whole-surface diffusion */
export function skinWeights(sk, parts, jawOf) {
  const B = sk.bones.length, bi = Object.fromEntries(sk.bones.map((b, i) => [b, i])), H = sk.H;
  const segs = sk.bones.map(b => [sk.J[sk.seg[b][0]], sk.J[sk.seg[b][1]]]), eps = .02 * H;
  // 1. weld every point of every piece (pieces that touch share weights, so seams never open)
  const wid = new Map(), wpos = [], prims = [];
  for (const pt of parts) for (const p of pt.prims) {
    const nv = p.pos.length / 3, map = new Uint32Array(nv);
    for (let i = 0; i < nv; i++) { const k = Math.round(p.pos[i * 3] / H * 2e4) + ',' + Math.round(p.pos[i * 3 + 1] / H * 2e4) + ',' + Math.round(p.pos[i * 3 + 2] / H * 2e4); let v = wid.get(k); if (v === undefined) { v = wpos.length / 3; wid.set(k, v); wpos.push(p.pos[i * 3], p.pos[i * 3 + 1], p.pos[i * 3 + 2]); } map[i] = v; }
    prims.push({ p, map });
  }
  const nw = wpos.length / 3;
  // 2. region of each welded point (nearest sample point), allowed bones, first weights from distance to each bone
  const cell = .04 * H, grid = new Map(); for (let i = 0; i < sk.P.length / 3; i++) { const k = Math.floor(sk.P[i * 3] / cell) + ',' + Math.floor(sk.P[i * 3 + 1] / cell) + ',' + Math.floor(sk.P[i * 3 + 2] / cell); let a = grid.get(k); if (!a) grid.set(k, a = []); a.push(i); }
  const nearReg = p => { const cx = Math.floor(p[0] / cell), cy = Math.floor(p[1] / cell), cz = Math.floor(p[2] / cell); let best = -1, bd = Infinity;
    for (let r = 0; r <= 3 && best < 0; r++) for (let dx = -r; dx <= r; dx++) for (let dy = -r; dy <= r; dy++) for (let dz = -r; dz <= r; dz++) { if (Math.max(Math.abs(dx), Math.abs(dy), Math.abs(dz)) !== r) continue; const a = grid.get((cx + dx) + ',' + (cy + dy) + ',' + (cz + dz)); if (!a) continue; for (const i of a) { const d = (sk.P[i * 3] - p[0]) ** 2 + (sk.P[i * 3 + 1] - p[1]) ** 2 + (sk.P[i * 3 + 2] - p[2]) ** 2; if (d < bd) { bd = d; best = i; } } }
    return best < 0 ? 0 : sk.region[best]; };
  const W0 = new Float32Array(nw * B), coef = new Float32Array(nw);
  for (let w = 0; w < nw; w++) {
    const p = [wpos[w * 3], wpos[w * 3 + 1], wpos[w * 3 + 2]], allow = sk.allow(nearReg(p), p); let tot = 0;
    for (const b of allow) { const j = bi[b]; if (j == null || b === 'jaw') continue; const d = segD(p, segs[j][0], segs[j][1]), x = 1 / ((d * d + eps * eps) ** 2); W0[w * B + j] += x; tot += x; }
    for (let j = 0; j < B; j++) W0[w * B + j] /= tot || 1;
    coef[w] = sk.blend ? sk.blend(p) : .25;
  }
  // 3. diffuse over a coarse grid of the surface (cells joined only where the surface is): smooth over centimetres,
  //    not over a few tiny triangles, and never across a gap (left and right legs stay apart)
  const vc = Math.max(H / 110, Math.cbrt(1) * 0), vid = new Map(), vOf = new Int32Array(nw); let nvx = 0;
  for (let w = 0; w < nw; w++) { const k = Math.floor(wpos[w * 3] / vc) + ',' + Math.floor(wpos[w * 3 + 1] / vc) + ',' + Math.floor(wpos[w * 3 + 2] / vc); let v = vid.get(k); if (v === undefined) { v = nvx++; vid.set(k, v); } vOf[w] = v; }
  const VW = new Float32Array(nvx * B), cnt = new Float32Array(nvx), vco = new Float32Array(nvx);
  for (let w = 0; w < nw; w++) { const v = vOf[w]; cnt[v]++; vco[v] += coef[w]; for (let j = 0; j < B; j++) VW[v * B + j] += W0[w * B + j]; }
  for (let v = 0; v < nvx; v++) { vco[v] /= cnt[v]; for (let j = 0; j < B; j++) VW[v * B + j] /= cnt[v]; }
  const nbSet = new Map(); const link = (a, b) => { if (a === b) return; const k = a < b ? a * nvx + b : b * nvx + a; nbSet.set(k, [a, b]); };
  for (const { p, map } of prims) { const I = p.idx; for (let t = 0; t + 2 < I.length; t += 3) { const a = vOf[map[I[t]]], b = vOf[map[I[t + 1]]], c = vOf[map[I[t + 2]]]; link(a, b); link(b, c); link(c, a); } }
  const deg = new Uint32Array(nvx); for (const [a, b] of nbSet.values()) { deg[a]++; deg[b]++; }
  const off = new Uint32Array(nvx + 1); for (let v = 0; v < nvx; v++) off[v + 1] = off[v] + deg[v];
  const nb = new Uint32Array(off[nvx]), fill = off.slice(0, nvx); for (const [a, b] of nbSet.values()) { nb[fill[a]++] = b; nb[fill[b]++] = a; }
  let cur = VW, nxt = new Float32Array(nvx * B); const ITER = 36;
  for (let it = 0; it < ITER; it++) {
    for (let v = 0; v < nvx; v++) { const k = off[v + 1] - off[v], c = vco[v]; if (!k) { for (let j = 0; j < B; j++) nxt[v * B + j] = cur[v * B + j]; continue; }
      for (let j = 0; j < B; j++) { let s = 0; for (let q = off[v]; q < off[v + 1]; q++) s += cur[nb[q] * B + j]; nxt[v * B + j] = (1 - c) * cur[v * B + j] + c * s / k; } }
    [cur, nxt] = [nxt, cur];
  }
  // 4. each point: mostly the smoothed cell weights, a little of its own, top four bones
  const out = [];
  for (const { p, map } of prims) {
    const nv = p.pos.length / 3, joints = new Uint8Array(nv * 4), weights = new Float32Array(nv * 4), jw = jawOf ? jawOf(p) : null;
    for (let i = 0; i < nv; i++) {
      const w = map[i], v = vOf[w], row = [];
      for (let j = 0; j < B; j++) { const x = .82 * cur[v * B + j] + .18 * W0[w * B + j]; if (x > 1e-5) row.push([x, j]); }
      row.sort((a, b) => b[0] - a[0]); const top = row.slice(0, 4); while (top.length < 4) top.push([0, 0]);
      let s = top.reduce((t, r) => t + r[0], 0) || 1; for (let k = 0; k < 4; k++) { joints[i * 4 + k] = top[k][1]; weights[i * 4 + k] = top[k][0] / s; }
      const jv = jw ? clamp(jw[i], 0, 1) : 0;
      if (jv > 0 && bi.jaw != null) { const keep = [0, 1, 2].map(k => [weights[i * 4 + k] * (1 - jv), joints[i * 4 + k]]).filter(r => r[1] !== bi.jaw); const r2 = [[jv, bi.jaw], ...keep].slice(0, 4); while (r2.length < 4) r2.push([0, 0]); const s2 = r2.reduce((t, r) => t + r[0], 0) || 1; for (let k = 0; k < 4; k++) { joints[i * 4 + k] = r2[k][1]; weights[i * 4 + k] = r2[k][0] / s2; } }
      const sum = weights[i * 4] + weights[i * 4 + 1] + weights[i * 4 + 2]; weights[i * 4 + 3] = Math.max(0, 1 - sum);
    }
    out.push({ p, joints, weights });
  }
  return { out, cells: nvx, welded: nw };
}

/* ================================================================== writing the skinned GLB */
function frameOut(sk, fn, t) {
  const r = fn(t), G = r.G;
  for (const b of sk.bones) if (!G[b]) { const p = sk.parent[b]; G[b] = p ? G[p] || Q0 : Q0; }
  const L = {};
  for (const b of sk.bones) { const p = sk.parent[b]; let q = qn(p ? qmul(qinv(G[p]), G[b]) : G[b]); const lim = limitOf(b), a = qangle(q); if (a > lim) q = slerp(Q0, q, lim / a); L[b] = q; }
  return { L, off: r.off || [0, 0, 0] };
}
export function writeAnimal(doc, sk, clips, info, tpl) {
  const { json } = doc, acc = adder(doc), parts = doc.parts.filter(p => !p.skinned), root = json.nodes.length, sceneIx = json.scene || 0;
  const nodeOf = {}; json.nodes.push({ name: 'rig_root', children: [] });
  sk.bones.forEach(b => { nodeOf[b] = json.nodes.length; const p = sk.parent[b]; json.nodes.push({ name: b, translation: (p ? sub(sk.J[b], sk.J[p]) : sk.J[b]).map(Math.fround) }); });
  for (const b of sk.bones) { const p = sk.parent[b], pn = p ? json.nodes[nodeOf[p]] : json.nodes[root]; pn.children = [...(pn.children || []), nodeOf[b]]; }
  const ibm = new Float32Array(sk.bones.length * 16); sk.bones.forEach((b, i) => ibm.set([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -sk.J[b][0], -sk.J[b][1], -sk.J[b][2], 1], i * 16));
  json.skins = [{ name: 'rig', skeleton: root, joints: sk.bones.map(b => nodeOf[b]), inverseBindMatrices: acc(ibm, 'MAT4') }];
  const jawOf = p => { const a = json.meshes[p._mesh]?.primitives[p.k]?.attributes?._JAW; return a != null && sk.J.jaw ? accessorF(doc, a) : null; };
  for (const pt of parts) for (const p of pt.prims) p._mesh = pt.mesh;
  const t0 = Date.now(), { out, cells, welded } = skinWeights(sk, parts, jawOf), wsec = (Date.now() - t0) / 1000;
  const byPrim = new Map(out.map(o => [o.p, o])), meshNodes = []; let worst = 0, verts = 0;
  for (const pt of parts) {
    const old = json.meshes[pt.mesh], prims = [];
    for (const p of pt.prims) {
      const prim = JSON.parse(JSON.stringify(old.primitives[p.k])), { joints, weights } = byPrim.get(p); delete prim.attributes._JAW;
      for (let i = 0; i < weights.length; i += 4) worst = Math.max(worst, Math.abs(1 - (weights[i] + weights[i + 1] + weights[i + 2] + weights[i + 3])));
      verts += p.pos.length / 3;
      prim.attributes.POSITION = acc(Float32Array.from(p.pos), 'VEC3', 5126, { target: 34962, minmax: true });
      if (p.nor) prim.attributes.NORMAL = acc(Float32Array.from(p.nor), 'VEC3', 5126, { target: 34962 }); else delete prim.attributes.NORMAL;
      delete prim.attributes.TANGENT;
      prim.attributes.JOINTS_0 = acc(joints, 'VEC4', 5121, { target: 34962 }); prim.attributes.WEIGHTS_0 = acc(weights, 'VEC4', 5126, { target: 34962 });
      if (prim.targets) { const m = pt.matrix, lin = [m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]], ident = lin.every((v, i) => Math.abs(v - [1, 0, 0, 0, 1, 0, 0, 0, 1][i]) < 1e-9);
        prim.targets = prim.targets.map(t => { const o = {}; if (t.POSITION != null) { if (ident) o.POSITION = t.POSITION; else { const d = accessorF(doc, t.POSITION), o2 = new Float32Array(d.length); for (let i = 0; i < d.length; i += 3) for (let r = 0; r < 3; r++) o2[i + r] = lin[r] * d[i] + lin[3 + r] * d[i + 1] + lin[6 + r] * d[i + 2]; o.POSITION = acc(o2, 'VEC3', 5126, { minmax: true }); } } if (t.NORMAL != null && ident) o.NORMAL = t.NORMAL; return o; }); }
      prims.push(prim);
    }
    json.meshes.push({ name: (old.name || pt.name) + '_rigged', primitives: prims, ...(old.weights ? { weights: old.weights } : {}), ...(old.extras ? { extras: old.extras } : {}) });
    meshNodes.push(json.nodes.length); json.nodes.push({ name: pt.name, mesh: json.meshes.length - 1, skin: 0 });
    if (pt.node >= 0) delete json.nodes[pt.node].mesh;
  }
  const sc = json.scenes[sceneIx]; sc.nodes = [...sc.nodes, root, ...meshNodes];
  json.animations = json.animations || [];
  const rootB = sk.bones[0], restT = b => sk.parent[b] ? sub(sk.J[b], sk.J[sk.parent[b]]) : sk.J[b];
  for (const [name, [dur, fn, meta = {}]] of Object.entries(clips)) {
    const nf = Math.max(2, Math.round(dur * FPS)), once = meta.loop === false || ONCE.has(name), T = Float32Array.from({ length: nf + 1 }, (_, k) => k / FPS), frames = [];
    for (let k = 0; k <= nf; k++) frames.push(frameOut(sk, fn, once ? k / nf : (k % nf) / nf));
    const input = acc(T, 'SCALAR', 5126, { minmax: true }), samplers = [], channels = []; let hold2 = null;
    for (const b of sk.bones) {
      const Q = new Float32Array((nf + 1) * 4); let moved = false;
      frames.forEach((f, k) => { let q = f.L[b]; if (k && q[0] * Q[(k - 1) * 4] + q[1] * Q[(k - 1) * 4 + 1] + q[2] * Q[(k - 1) * 4 + 2] + q[3] * Q[(k - 1) * 4 + 3] < 0) q = q.map(x => -x); Q.set(q, k * 4); if (Math.abs(q[3]) < .99999) moved = true; });
      if (!moved) { hold2 = hold2 || acc(Float32Array.from([0, dur]), 'SCALAR', 5126, { minmax: true }); samplers.push({ input: hold2, output: acc(Float32Array.from([...Q.subarray(0, 4), ...Q.subarray(0, 4)]), 'VEC4'), interpolation: 'LINEAR' }); channels.push({ sampler: samplers.length - 1, target: { node: nodeOf[b], path: 'rotation' } }); continue; }
      samplers.push({ input, output: acc(Q, 'VEC4'), interpolation: 'LINEAR' }); channels.push({ sampler: samplers.length - 1, target: { node: nodeOf[b], path: 'rotation' } });
    }
    const Tr = new Float32Array((nf + 1) * 3); frames.forEach((f, k) => Tr.set(add(restT(rootB), f.off), k * 3));
    samplers.push({ input, output: acc(Tr, 'VEC3'), interpolation: 'LINEAR' }); channels.push({ sampler: samplers.length - 1, target: { node: nodeOf[rootB], path: 'translation' } });
    json.animations.push({ name, samplers, channels, extras: { category: categoryOf(name), loop: !once, ...(meta.speed ? { speed_mps: meta.speed } : {}), ...(meta.gait ? { gait: meta.gait } : {}) } });
  }
  prune(json);
  const feet = (sk.legs || []).map(l => ({ bone: l.bones[4], tip: sub(sk.J[l.tipJ], sk.J[l.bones[4]]).map(x => +x.toFixed(5)) }));
  const clipInfo = Object.fromEntries(Object.entries(clips).map(([n, [d, , m = {}]]) => [n, { dur: d, loop: !(m.loop === false || ONCE.has(n)), category: categoryOf(n), ...(m.speed ? { speed: m.speed } : {}), ...(m.ik ? { ik: true } : {}) }]));
  return { worst, verts, wsec, cells, welded, feet, clipInfo };
}

/* ================================================================== entry: rig one animal */
export function rigAnimal(doc, P, box, { kind, title = '', body = '', flip = false, legs = 0, shape = '' } = {}) {
  const tpl = chooseTemplate({ body, title, shape: legs === 2 ? 'biped' : shape }), notes = [`Template: ${PLANS[tpl.plan]?.label || tpl.plan} (${tpl.why}).`];
  let sk;
  if (tpl.plan === 'biped' || legs === 2) sk = bipedV2(P, box, flip, tpl, notes);
  else if (['quadruped', 'primate', 'reptile'].includes(tpl.plan)) { if (tpl.plan === 'reptile' && !tpl.stance) tpl.stance = 'sprawl'; if (tpl.plan === 'primate' && !tpl.stance) tpl.stance = 'plantigrade'; sk = quadV2(P, box, flip, tpl, notes); }
  else return { unsupported: tpl };
  if (sk.refuse) return { refuse: sk.refuse, tpl };
  if (sk.kind === 'biped' && tpl.plan !== 'biped') { tpl.plan = 'biped'; }
  return { sk, tpl };
}
export { fk, placeLeg, legSetup, twoBone };
