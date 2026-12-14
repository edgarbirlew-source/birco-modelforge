/* Hero hair: a scalp cap plus layered, tapered locks that follow the head surface (head-centre frame). Painted with the hair tile (dark roots, warm highlight band, strand streaks).
   Waves come from locks that swing around the head while rising and falling off the scalp, curled ends come from small spiral locks at the hairline. */
import { Mesh, V, grid, pipe, clamp, sm, lerp } from './mesh.mjs';
import { HP, headNormal } from './head.mjs';
import { htUV } from './paint.mjs';
const PI = Math.PI, rnd = (k) => { const s = Math.sin(k * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const edge = (th) => { const a = Math.abs(th > PI ? th - 2 * PI : th); return 0.8 - 0.64 * sm(0.28, 1.15, a) - 0.5 * sm(1.9, 3.1, a); };
export function heroHair(c, o) {
  o = o || {}; const M = new Mesh(), W = (p) => [['head', 1]];
  const LD = !!o.lod, N = LD ? 16 : 28, NV = LD ? 4 : 6, PN = LD ? 4 : 6, PS = LD ? 4 : 5, eachK = (n, f) => { const st = LD ? 2 : 1; for (let k = 0; k < n; k += st) f(k); };
  grid(M, N, NV, (i, j) => { const th = (i / N) * PI * 2, e = edge(th); return HP(th, lerp(PI / 2 - 0.001, e, j / NV), 0.013); }, { uvAt: (i, j) => htUV('hair', 0.1 + 0.75 * (j / NV), (i % N) / N), shade: () => 0.95, out: (p) => headNormal(p) });
  const lock = (th0, ph0, dth, dph, p0, p1, bulge, r0, wave, wf, n = PN, sides = PS) => {
    const bo = (BO = (BO + 0.137) % 0.8) + 0.05, path = []; for (let k = 0; k < n; k++) { const t = k / (n - 1), th = th0 + dth * t + wave * Math.sin(t * PI * 2 * wf), ph = ph0 + dph * t + wave * 0.35 * Math.cos(t * PI * 2 * wf), push = lerp(p0, p1, t) + bulge * Math.sin(t * PI); path.push(HP(th, ph, push)); }
    const rad = (t) => r0 * (0.5 + 0.65 * Math.sin(PI * (0.08 + 0.78 * t))) * (t > 0.85 ? 1 - 1.4 * (t - 0.85) : 1) + 0.001;
    pipe(M, path, rad, sides, { uvAt: (i, j) => htUV('hair', j / (n - 1), bo + 0.1 * ((i % sides) / sides)), shade: () => 1, out: (p, j) => p.clone().sub(path[j]) });
  };
  let BO = 0.1; const dir = o.part === 'left' ? -1 : 1;
  /* A: crown waves */
  eachK(12, (k) => { const th0 = (k / 12) * PI * 2 + (rnd(k) - 0.5) * 0.3, th = th0 > PI ? th0 - 2 * PI : th0, e = edge(th); lock(th, 1.36 + 0.1 * (rnd(k + 5) - 0.5), (0.28 + 0.2 * rnd(k + 9)) * dir, (e + 0.14) - 1.36, 0.016, 0.02, 0.03 + 0.012 * rnd(k + 2), 0.032, 0.13, 1.4 + rnd(k)); });
  /* B: front quiff, swept to one side and rising off the forehead */
  eachK(7, (k) => { const t = k / 6, th0 = (-0.65 + 1.3 * t) + (rnd(k + 20) - 0.5) * 0.12; lock(th0, 1.12 - 0.07 * Math.abs(t - 0.5) * 2 + 0.05 * rnd(k), (0.35 + 0.2 * rnd(k + 3)) * dir, -(0.34 + 0.12 * rnd(k + 4)), 0.02, 0.07 + 0.015 * rnd(k + 6), 0.02, 0.03, 0.1, 1.2 + rnd(k + 7)); });
  /* C: temples and sideburn locks that hug the sides above the ears */
  for (const s of [1, -1]) eachK(4, (k) => lock(s * (0.95 + 0.28 * k), 0.78 - 0.1 * k, s * 0.12, -0.34 - 0.06 * k, 0.026, 0.03, 0.016, 0.026, 0.07, 1.0 + 0.4 * k));
  /* D: back locks falling to the nape */
  eachK(8, (k) => { const th0 = PI + (k - 3.5) * 0.36; lock(th0, 0.72 - 0.08 * (k % 2), 0.1 * (k % 2 ? 1 : -1), -0.62, 0.02, 0.026, 0.026, 0.03, 0.08, 1.3); });
  /* E: curl tips: small spirals at the hairline edge */
  const curls = [[-0.8, 0], [0.6, 1], [1.3, 0], [-1.35, 1], [2.1, 0], [-2.2, 1], [2.8, 1], [-2.9, 0], [0.12, 1]];
  curls.forEach(([th, flip], k) => { if (LD && k % 2) return; const e = edge(th), base = HP(th, e + 0.06, 0.02), nrm = headNormal(base), up = V(0, 1, 0), u = up.clone().cross(nrm).normalize(), v = nrm.clone().cross(u).normalize(), path = []; const R0 = 0.022 + 0.006 * rnd(k);
    for (let q = 0; q <= 7; q++) { const t = q / 7, al = t * PI * 1.7 + (flip ? PI * 0.2 : 0), rr = R0 * (1 - 0.35 * t); path.push(base.clone().addScaledVector(nrm, 0.012 + 0.016 * t + rr * 0.35 * Math.sin(al)).addScaledVector(u, (flip ? -1 : 1) * rr * Math.sin(al)).addScaledVector(v, -0.012 - rr * (1 - Math.cos(al)) * 0.9)); }
    pipe(M, path, (t) => 0.014 * (1 - 0.65 * t) + 0.002, 5, { uvAt: (i, j) => htUV('hair', 0.35 + 0.6 * (j / 7), 0.3 + 0.1 * ((i % 5) / 5) + 0.05 * k), shade: () => 1, out: (p, j) => p.clone().sub(path[j]) }); });
  return M;
}
