/* Swappable hair, headwear and facial hair in the head-centre frame (origin mid-head, +Z forward). Every piece hugs the exact head surface from head.mjs,
   is tinted by a palette cell (hair colour or cloth colour) and shares the one atlas. */
import * as THREE from 'three';
import { Mesh, V, grid, tube, ball, strip, pipe, clamp, sm, lerp } from './mesh.mjs';
import { HP, AX, AY, AZ, headNormal } from './head.mjs';
import { heroHair } from './herohair.mjs';
const PI = Math.PI, hashf = (a) => { const s = Math.sin(a * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const hairShade = (R = 0.21) => (p, n) => clamp(0.7 + 0.3 * sm(0.9, 1.3, p.length() / R), 0.6, 1) * (0.9 + 0.1 * clamp(n.y * 0.5 + 0.5));
/* scalp cap: from the crown down to edge(theta) elevation */
function cap(M, col, edge, thick, N = 20, NV = 5) {
  grid(M, N, NV, (i, j) => { const th = (i / N) * PI * 2, ph = lerp(PI / 2, edge(th > PI ? th - 2 * PI : th), j / NV); return HP(th, ph, thick); }, { cell: () => col, shade: (p, n) => clamp(0.74 + 0.26 * sm(-0.1, 0.12, p.y) , 0.6, 1) * (0.92 + 0.08 * clamp(n.y * 0.5 + 0.5)), out: (p) => headNormal(p), normal: (p) => headNormal(p) });
}
const clump = (M, col, th, ph, push, r, sx = 1, sy = 1) => ball(M, HP(th, ph, push), [r * sx, r * sy, r], 8, 4, { cell: () => col, shade: hairShade() });
export const hairEdgeDefault = (th) => 0.74 - 0.62 * sm(0.25, 1.7, Math.abs(th)) - 0.95 * sm(1.7, PI, Math.abs(th));
const rows = (M, col, list) => list.forEach(([ph, n, push, r, o]) => { o = o || {}; for (let k = 0; k < n; k++) { const th = (k / n) * PI * 2 + (o.off || 0) + (hashf(k + ph * 13) - 0.5) * 0.3; const t = th > PI ? th - 2 * PI : th; if (o.skip && o.skip(t)) continue; clump(M, col, t, ph + (hashf(k * 3 + ph * 7) - 0.5) * 0.18, push + (hashf(k + 9) - 0.5) * 0.01, r * (0.92 + 0.16 * hashf(k + ph)), o.sx, o.sy); } });
export const HAIR = {
  hero_wavy: (c, o) => heroHair(c, o),
  curly_short: (c) => { const M = new Mesh(); cap(M, c, hairEdgeDefault, 0.012); rows(M, c, [[1.42, 3, 0.04, 0.08, { off: 0.4 }], [1.05, 6, 0.032, 0.082, { skip: (t) => Math.abs(t) < 0.35 }], [0.6, 6, 0.022, 0.07, { skip: (t) => Math.abs(t) < 0.95 }], [0.15, 4, 0.016, 0.064, { skip: (t) => Math.abs(t) < 1.6, off: 0.2 }]]); clump(M, c, 0.15, 0.98, 0.05, 0.085, 1.2, 0.85); clump(M, c, 0.7, 0.9, 0.04, 0.07); clump(M, c, -0.55, 0.92, 0.04, 0.07); return M; },
  curly_big: (c) => { const M = new Mesh(); cap(M, c, hairEdgeDefault, 0.016); rows(M, c, [[1.45, 4, 0.05, 0.085], [1.1, 7, 0.05, 0.088, { skip: (t) => Math.abs(t) < 0.2 }], [0.68, 7, 0.036, 0.078, { skip: (t) => Math.abs(t) < 0.9 }], [0.22, 6, 0.026, 0.066, { skip: (t) => Math.abs(t) < 1.5 }]]); clump(M, c, 0.0, 1.0, 0.055, 0.088, 1.25, 0.85); return M; },
  buzz: (c) => { const M = new Mesh(); cap(M, c, hairEdgeDefault, 0.006, 20, 6); return M; },
  bun: (c) => { const M = new Mesh(); cap(M, c, (th) => 0.66 - 0.5 * sm(0.3, 1.7, Math.abs(th)) - 0.55 * sm(1.7, PI, Math.abs(th)), 0.011); ball(M, HP(PI, 1.05, 0.05), [0.07, 0.065, 0.07], 10, 5, { cell: () => c, shade: hairShade() }); clump(M, c, PI, 0.5, 0.03, 0.05, 1.5, 1); clump(M, c, 0.9, 0.8, 0.03, 0.05, 1, 1); clump(M, c, -0.9, 0.8, 0.03, 0.05, 1, 1); return M; },
  curly_long: (c, o) => { const M = new Mesh(); o = o || {}; cap(M, c, (th) => 0.66 - 0.5 * sm(0.25, 1.6, Math.abs(th)) - 0.5 * sm(1.7, PI, Math.abs(th)), 0.014); rows(M, c, [[0.95, 6, 0.04, 0.072, { skip: (t) => Math.abs(t) < 0.9 }], [0.4, 6, 0.04, 0.074, { skip: (t) => Math.abs(t) < 1.1 }], [-0.15, 6, 0.045, 0.074, { skip: (t) => Math.abs(t) < 1.2 }], [-0.7, 5, 0.04, 0.066, { skip: (t) => Math.abs(t) < 1.6 }]].slice(o.drop || 0)); return M; },
  braids_long: (c, o) => {
    const M = new Mesh(); cap(M, c, (th) => 0.7 - 0.55 * sm(0.3, 1.6, Math.abs(th)) - 0.5 * sm(1.7, PI, Math.abs(th)), 0.012); rows(M, c, [[1.35, 3, 0.05, 0.05], [0.95, 5, 0.035, 0.045, { skip: (t) => Math.abs(t) < 0.5 }]]);
    const bead = (o && o.bead) || 'gold'; const strands = [[1.5, 0.1, 1, 1], [1.7, -0.15, 1, 0.9], [-1.5, 0.1, 1, 1], [-1.7, -0.15, 1, 0.9], [2.5, -0.1, 0, 1], [-2.5, -0.1, 0, 1], [0.9, 0.6, 1, 0.8], [-0.9, 0.6, 1, 0.8]];
    strands.forEach(([th, ph, front, len], k) => {
      const p0 = HP(th, ph, 0.014), sx = Math.sign(th) || 1, zf = front ? 0.136 : -0.134, ax = front ? 0.15 + 0.02 * k % 3 * 0.1 : 0.12;
      const pts = front ? [p0, V(sx * (AX + 0.03), -0.06, p0.z * 0.6 + 0.05), V(sx * (ax + 0.04), -0.2, zf * 0.9), V(sx * ax, -0.38 * len - 0.05, zf), V(sx * ax * 0.96, -0.56 * len - 0.07, zf * 1.02), V(sx * ax * 0.94, -0.66 * len - 0.09, zf * 1.03)]
        : [p0, V(sx * 0.15, p0.y - 0.1, p0.z - 0.03), V(sx * 0.13, -0.17, -0.15), V(sx * 0.12, -0.38 * len - 0.05, -0.145), V(sx * 0.115, -0.56 * len - 0.07, -0.142), V(sx * 0.113, -0.66 * len - 0.09, -0.142)]; /* back braids fall straight behind the shoulders (no outward kink) */
      const path = new THREE.CatmullRomCurve3(pts).getPoints(10); pipe(M, path, (t) => 0.024 * (0.9 + 0.1 * Math.cos(t * 44)) * (1 - 0.3 * t) * (t > 0.96 ? 0.6 : 1), 6, { cell: (j) => (j >= 8 ? bead : c), shade: (p, n) => 0.82 + 0.18 * clamp(n.y * 0.5 + 0.6) });
    });
    return M;
  },
};
export const HEADWEAR = {
  hardhat: (c, c2) => {
    const M = new Mesh(), N = 20, th = 0.03; grid(M, N, 6, (i, j) => { const t = (i / N) * PI * 2, ph = lerp(PI / 2, 0.02, j / 6); const p = HP(t, ph, th); p.y += 0.004; return p; }, { cell: () => c, shade: (p, n) => 0.8 + 0.2 * clamp(n.y * 0.5 + 0.5), out: (p) => headNormal(p), normal: (p) => headNormal(p) });
    const brim = (i, j) => { const t = lerp(-1.25, 1.25, i / 12), base = HP(t, 0.02, th), d = V(Math.sin(t), 0, Math.cos(t)), r = [0, 0.07, 0.07, 0][j], y = [0.012, 0.004, -0.004, -0.008][j]; return base.clone().addScaledVector(d, r).add(V(0, y - 0.004, 0)); };
    grid(M, 12, 3, brim, { closeU: false, cell: () => c, shade: (p, n) => 0.82 + 0.18 * clamp(n.y * 0.5 + 0.5), out: (p) => p.clone().sub(V(0, -0.1, -0.02)) });
    const path = []; for (let k = 0; k <= 10; k++) path.push(HP(0, lerp(0.16, PI - 0.16, k / 10) , 0.04)); pipe(M, path.map((p, k) => { const t = k / 10, ph = lerp(0.16, PI - 0.16, t); const pt = HP(ph > PI / 2 ? PI : 0, ph > PI / 2 ? PI - ph : ph, 0.038); return pt; }), 0.012, 6, { cell: () => c2 || c, shade: () => 1 });
    return M;
  },
  straw: (c, c2) => {
    const R = [[0.21, 0.07], [0.3, 0.068], [0.36, 0.045], [0.365, 0.056], [0.31, 0.088], [0.225, 0.104], [0.213, 0.11], [0.212, 0.16], [0.2, 0.205], [0.15, 0.235], [0.08, 0.248], [0, 0.252]].map(([r, y]) => ({ y, rx: r, rz: r * 1.03 }));
    const M = new Mesh(); tube(M, R, 16, { cell: (j) => (j === 5 || j === 6 ? c2 : c), shade: (p, n) => 0.76 + 0.24 * clamp(n.y * 0.5 + 0.5) + (p.y < 0.075 ? -0.1 : 0) }); return M;
  },
  toque: (c) => {
    const M = new Mesh(); tube(M, [{ y: 0.07, rx: 0.205, rz: 0.212 }, { y: 0.14, rx: 0.212, rz: 0.22 }, { y: 0.2, rx: 0.224, rz: 0.228 }, { y: 0.215, rx: 0.2, rz: 0.2 }], 16, { cell: () => c, shade: (p, n) => 0.78 + 0.22 * clamp(n.y * 0.5 + 0.5) });
    ball(M, V(0, 0.3, 0), [0.15, 0.1, 0.15], 12, 6, { cell: () => c, shade: (p, n) => 0.78 + 0.22 * clamp(n.y * 0.5 + 0.5) });
    [[0.1, 0.28, 0.07], [-0.1, 0.28, 0.07], [0, 0.28, -0.11], [0, 0.28, 0.12]].forEach(([x, y, z]) => ball(M, V(x * 1.1, y + 0.03, z), [0.075, 0.075, 0.075], 8, 4, { cell: () => c, shade: (p, n) => 0.8 + 0.2 * clamp(n.y * 0.5 + 0.5) }));
    return M;
  },
  hijab: (c, c2) => {
    const M = new Mesh(), N = 20, NH = 10, NC = 4, phB = -0.95; const open = (ph) => 0.74 * Math.sqrt(Math.max(0, 1 - Math.pow((ph + 0.02) / 0.78, 2))) * (ph > 0.78 ? 0 : 1), thick = 0.02;
    const surf = (th, row) => { if (row <= NH) { const ph = lerp(PI / 2, phB, row / NH); return HP(th, ph, thick + 0.01 * sm(0.3, -0.9, ph)); } const k = (row - NH) / NC, b = HP(th, phB, thick + 0.01), s = Math.sin(th), co = Math.cos(th); return V(b.x * lerp(1, 1.12, k) + s * 0.01 * k, lerp(b.y, -0.37, k), b.z * lerp(1, 1.0, k) + co * 0.03 * k); };
    grid(M, N, NH + NC, (i, j) => { const ph = j <= NH ? lerp(PI / 2, phB, j / NH) : phB, o = open(ph), th = o + (2 * PI - 2 * o) * (i / N); return surf(th, j); }, { closeU: false, cell: (i, j) => (j >= NH + NC - 1 ? c2 : c), shade: (p, n) => clamp(0.78 + 0.22 * clamp(n.y * 0.5 + 0.5) - 0.12 * sm(-0.2, -0.42, p.y), 0.6, 1), out: (p) => V(p.x, p.y * 0.2, p.z) });
    return M;
  },
};
export const FACIAL = {
  beard: (c) => { const M = new Mesh(), N = 14, NV = 4, edge = (th) => -0.74 + 0.95 * sm(0.5, 1.45, Math.abs(th)); grid(M, N, NV, (i, j) => { const th = lerp(-1.75, 1.75, i / N), ph = lerp(edge(th), -1.3, j / NV); return HP(th, ph, 0.012 + 0.006 * Math.sin(j / NV * PI)); }, { closeU: false, cell: () => c, shade: (p, n) => 0.78 + 0.22 * clamp(n.y * 0.5 + 0.5) - 0.08 * sm(-0.1, -0.2, -p.y) * 0, out: (p) => headNormal(p), normal: (p) => headNormal(p) }); return M; },
  mustache: (c) => {
    const M = new Mesh(), pts = []; for (let k = 0; k <= 8; k++) { const t = k / 8, x = (t - 0.5) * 0.105, y = -0.077 - 0.016 * Math.pow(2 * t - 1, 2) + 0.012 * Math.exp(-Math.pow((t - 0.5) / 0.1, 2)) * -0; const p = HP(Math.asin(clamp(x / (AX * 0.97), -1, 1)), Math.asin(clamp(y / AY, -1, 1)), 0.016); pts.push(p); }
    pipe(M, pts, (t) => [0.012 * (1 - 0.7 * Math.pow(Math.abs(2 * t - 1), 2)) + 0.003, 0.012 * (1 - 0.5 * Math.pow(Math.abs(2 * t - 1), 2)) + 0.003], 6, { cell: () => c, shade: (p, n) => 0.8 + 0.2 * clamp(n.y * 0.5 + 0.5) }); return M;
  },
};
