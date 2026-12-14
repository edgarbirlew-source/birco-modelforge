/* Painted hero tiles baked into the one 1024 atlas (below the swatch rows and the 128 px tiles): hoodie torso, sleeve, jeans, hair and a skin warmth ramp.
   Everything is procedural 2D painting (soft strokes, gradients, fabric grain), no external images. Tiles are addressed with unit coordinates (a, b):
   a wraps around a limb or torso (0 = front centre), b runs top to bottom of the image. */
export const SIZE = 1024;
export const HT = { torso: { x: 0, y: 384, w: 256, h: 256 }, jeans: { x: 256, y: 384, w: 256, h: 256 }, sleeve: { x: 512, y: 384, w: 128, h: 256 }, hair: { x: 640, y: 384, w: 128, h: 256 }, shoe: { x: 768, y: 384, w: 256, h: 128 }, hood: { x: 768, y: 512, w: 128, h: 128 } };
export const HM = 3;
HT.eyea_brown = { x: 0, y: 640, w: 128, h: 128 }; HT.eyea_green = { x: 128, y: 640, w: 128, h: 128 }; HT.eyea_hazel = { x: 256, y: 640, w: 128, h: 128 }; HT.eyea_blue = { x: 384, y: 640, w: 128, h: 128 };
/* almond eye outline in tile space: X in -1..1 (outer corner +1), returns upper and lower lid Y */
export const almond = (X) => { const q = Math.max(0, 1 - X * X); return { yu: 0.5 * Math.pow(q, 0.72) + 0.1 * X, yl: -0.3 * Math.pow(q, 0.8) + 0.1 * X }; };
export const htUV = (name, a, b) => { const r = HT[name]; return [(r.x + HM + a * (r.w - 2 * HM)) / SIZE, (r.y + HM + b * (r.h - 2 * HM)) / SIZE]; };
const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mx = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const hash = (x, y) => { let h = (x * 374761393 + y * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
const vnoise = (x, y) => { const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi, u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy); return hash(xi, yi) * (1 - u) * (1 - v) + hash(xi + 1, yi) * u * (1 - v) + hash(xi, yi + 1) * (1 - u) * v + hash(xi + 1, yi + 1) * u * v; };
const fbm = (x, y) => vnoise(x, y) * 0.55 + vnoise(x * 2.1, y * 2.1) * 0.3 + vnoise(x * 4.3, y * 4.3) * 0.15;
/* distance from point to polyline in (x, y) */
function pd(px, py, pts) { let best = 1e9; for (let i = 0; i < pts.length - 1; i++) { const [ax, ay] = pts[i], [bx, by] = pts[i + 1], dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1))), ex = ax + dx * t - px, ey = ay + dy * t - py, d = Math.hypot(ex, ey); if (d < best) best = d; } return best; }
const soft = (d, w, f = 1.6) => 1 - sm(w * 0.5, w * f, d); /* 1 on the stroke, soft edge */
/* wrap-aware a distance: returns shortest signed a delta in [-0.5, 0.5] */
const da = (a, a0) => { let d = a - a0; d -= Math.round(d); return d; };
const rgbA = (c) => [c[0], c[1], c[2]];
export const HERO_COLORS = { hoodie: [76, 112, 86], hoodieHi: [112, 150, 118], hoodieLo: [46, 74, 58], tee: [240, 230, 208], teeLo: [196, 184, 160], jeans: [66, 100, 146], jeansHi: [106, 138, 180], jeansLo: [42, 66, 106], cuff: [118, 142, 180], cuffLo: [84, 106, 146], charcoal: [46, 48, 56] };
/* ---------------- torso hoodie, open zip front over a cream tee. Image y 0 = collar (world y 1.0), 1 = hem bottom (world y 0.62) ---------------- */
export function torsoTile(K) {
  K = Object.assign({}, HERO_COLORS, K || {});
  const R = 0.17; /* metres per full radian, to measure strokes in arc length */
  const folds = [[[1.0, 0.3], [1.15, 0.45], [1.3, 0.62]], [[1.28, 0.2], [1.42, 0.38], [1.5, 0.55]], [[-1.0, 0.34], [-1.18, 0.5], [-1.32, 0.66]], [[-1.3, 0.22], [-1.45, 0.4], [-1.55, 0.58]], [[0.62, 0.62], [0.78, 0.7], [0.92, 0.8]], [[-0.62, 0.64], [-0.8, 0.72], [-0.94, 0.82]], [[2.4, 0.5], [2.8, 0.6], [3.14, 0.66]], [[-2.4, 0.52], [-2.8, 0.62], [-3.14, 0.68]]].map((l) => l.map(([t, b]) => [t * R, b]));
  return (a, b) => {
    const th = a * Math.PI * 2, thw = Math.atan2(Math.sin(th), Math.cos(th)), ax = thw * R, y = 1.0 - b * 0.38, grain = fbm(a * 190, b * 90) - 0.5;
    let c = mx(K.hoodieHi, K.hoodie, sm(0.0, 0.5, b)); c = mx(c, K.hoodieLo, sm(0.45, 1.0, b) * 0.55);
    c = mx(c, K.hoodieLo, 0.14 * (0.5 - 0.5 * Math.cos(th - Math.PI)) * 0 + 0.12 * Math.abs(Math.sin(th)));            /* sides a touch darker, front and back lit */
    /* fold strokes: dark crease with a lit lip below it */
    let crease = 0, lip = 0; folds.forEach((l) => { const pp = l.map(([x, yb]) => [x, yb * 0.4]), q = [ax, b * 0.4], d = pd(q[0], q[1], pp); crease = Math.max(crease, soft(d, 0.012)); lip = Math.max(lip, soft(pd(q[0], q[1] - 0.016, pp), 0.014) * (1 - soft(d, 0.012))); });
    c = mx(c, K.hoodieLo, crease * 0.42); c = mx(c, K.hoodieHi, lip * 0.28);
    /* under-arm shadow and shoulder light */
    c = mx(c, K.hoodieLo, 0.55 * Math.exp(-Math.pow((Math.abs(thw) - Math.PI / 2) / 0.35, 2)) * sm(0.45, 0.0, b));
    c = mx(c, K.hoodieHi, 0.22 * sm(0.18, 0.0, b) * (0.5 + 0.5 * Math.cos(th)));
    /* hem rib */
    const hemB = 0.74; if (b > hemB) { const rib = 0.5 + 0.5 * Math.cos(a * Math.PI * 2 * 64); c = mx(K.hoodieLo, mx(K.hoodie, K.hoodieLo, 0.5), 0.55 + 0.35 * rib * 0.0); c = mx(c, K.hoodieLo, 0.4 * rib); c = mx(c, K.hoodieHi, 0.18 * (1 - rib) * sm(1.0, 0.8, b)); c = mx(c, K.hoodieLo, 0.5 * sm(0.96, 1.0, b)); }
    c = mx(c, K.hoodieHi, 0.5 * soft(Math.abs(b - hemB), 0.01));  /* hem seam highlight */
    c = mx(c, K.hoodieLo, 0.6 * soft(Math.abs(b - hemB - 0.014), 0.008));
    /* open front: cream tee, zip tape on both edges, charcoal crew collar at the top */
    const open = 0.15 + 0.13 * (1 - b) ** 1.6; /* half angle, widens toward the collar */
    const inOpen = Math.abs(thw) < open && b < hemB;
    if (Math.abs(thw) < open + 0.05 && b < hemB) {
      const tape = soft(Math.abs(Math.abs(thw) - open - 0.012), 0.022), teeth = soft(Math.abs(Math.abs(thw) - open + 0.012), 0.008) * (0.6 + 0.4 * Math.sin(b * 600));
      c = mx(c, K.hoodieLo, tape * 0.9); c = mx(c, K.hoodieHi, tape * 0.28); c = mx(c, [196, 200, 204], teeth * 0.5);
    }
    if (inOpen) {
      let t = mx(K.tee, K.teeLo, 0.35 * (Math.abs(thw) / open) ** 2 + 0.25 * sm(0.0, 0.8, b)); t = mx(t, K.teeLo, 0.3 * Math.max(soft(pd(ax, b * 0.4, [[-0.03, 0.26], [0.01, 0.3], [0.04, 0.32]]), 0.012), 0)); t = mx(t, K.teeLo, 0.4 * sm(0.62, 0.74, b));
      c = mx(c, t, sm(open, open - 0.025, Math.abs(thw)));
    }
    c = mx(c, K.hoodieLo, 0.18 * (grain + 0.5));
    return c.map((v, i) => Math.max(0, Math.min(255, v * (1 + 0.1 * grain * (i === 1 ? 1 : 1)))));
  };
}
/* ---------------- sleeve: a runs around the arm (0 = front), b from shoulder (0) to cuff end (1). Elbow near b=0.52 ---------------- */
export function sleeveTile(K) {
  K = Object.assign({}, HERO_COLORS, K || {});
  return (a, b) => {
    const th = a * Math.PI * 2, grain = fbm(a * 120, b * 160) - 0.5; let c = mx(K.hoodieHi, K.hoodie, sm(0.0, 0.35, b)); c = mx(c, K.hoodieLo, 0.55 * (0.5 - 0.5 * Math.cos(th - 0.5)) * 0.6 + 0.0);
    c = mx(c, K.hoodieLo, 0.2 * sm(0.3, 0.6, Math.abs(Math.sin(th))) );
    /* elbow creases on the inside of the bend (front), compressed wrist stack on all sides */
    for (let k = 0; k < 2; k++) { const bb = 0.5 + 0.04 * k, w = 0.5 + 0.5 * Math.cos(th), wob = 0.006 * Math.sin(th * 3 + k); const d = Math.abs(b - bb - wob * 0.5); c = mx(c, K.hoodieLo, soft(d, 0.012) * (0.15 + 0.4 * w)); c = mx(c, K.hoodieHi, soft(Math.abs(b - bb - 0.018), 0.012) * (0.12 + 0.12 * w) * (1 - soft(d, 0.012))); }
    for (const [bb, am] of [[0.66, 0.5], [0.715, 0.8], [0.775, 0.6]]) { const bw = bb + 0.012 * Math.sin(th * 2 + bb * 9), d = Math.abs(b - bw); c = mx(c, K.hoodieLo, soft(d, 0.011) * 0.42 * am); c = mx(c, K.hoodieHi, soft(Math.abs(b - bw - 0.018), 0.013) * 0.26 * am * (1 - soft(d, 0.011))); }
    /* upper-arm diagonal pull from the shoulder */
    for (const s of [0, 0.5]) { const d = pd(da(a, s) * 0.5, b * 0.7, [[0, 0.04], [0.01, 0.22], [0.0, 0.3]]); c = mx(c, K.hoodieLo, soft(d, 0.02) * 0.28); }
    /* shoulder seam, ribbed cuff, rolled cream tee cuff */
    c = mx(c, K.hoodieLo, 0.5 * soft(Math.abs(b - 0.05), 0.01));
    if (b > 0.855) { const rib = 0.5 + 0.5 * Math.cos(a * Math.PI * 2 * 30); c = mx(K.hoodieLo, K.hoodie, 0.35 + 0.25 * (1 - rib)); c = mx(c, K.hoodieLo, 0.4 * soft(Math.abs(b - 0.855), 0.01)); }
    if (b > 0.935) { let t = mx(K.tee, K.teeLo, 0.4 * (0.5 - 0.5 * Math.cos(th - 3.14159)) * 0.8 + 0.25 * sm(0.935, 1.0, b)); t = mx(t, K.teeLo, 0.5 * soft(Math.abs(b - 0.935), 0.01)); c = t; }
    c = mx(c, K.hoodieLo, 0.18 * (grain + 0.5) * (b < 0.935 ? 1 : 0));
    return c.map((v) => Math.max(0, Math.min(255, v * (1 + 0.1 * grain))));
  };
}
/* ---------------- jeans leg: a around (0 = front, 0.25 = outer side of the left leg, 0.75 = inner), b from the hip (0) to the hem bottom (1) ---------------- */
export function jeansTile(K) {
  K = Object.assign({}, HERO_COLORS, K || {});
  return (a, b) => {
    const th = a * Math.PI * 2, grain = fbm(a * 260, b * 220) - 0.5, weave = 0.5 + 0.5 * Math.sin(a * 900) * Math.sin(b * 700);
    let c = mx(K.jeans, K.jeansLo, 0.25 * sm(0.0, 1.0, b));
    /* worn fade: front of thigh and knee, soft highlights down the shin */
    const front = Math.max(0, Math.cos(th)); c = mx(c, K.jeansHi, 0.4 * front * (Math.exp(-Math.pow((b - 0.22) / 0.14, 2)) + 0.8 * Math.exp(-Math.pow((b - 0.5) / 0.08, 2))));
    c = mx(c, K.jeansHi, 0.14 * front * sm(0.4, 0.8, b));
    c = mx(c, K.jeansLo, 0.3 * Math.max(0, -Math.cos(th)) * 0.7);
    /* whiskers at the hip and honeycomb behind the knee */
    for (let k = 0; k < 7; k++) { const sx = -0.16 + 0.056 * k, d = pd(da(a, 0) , b, [[sx * 0.6, 0.02 + 0.02 * (k % 2)], [sx * 0.6 + 0.018, 0.1 + 0.015 * k % 3]]); c = mx(c, K.jeansHi, 0.35 * soft(d, 0.006) * Math.max(0, Math.cos(th))); }
    const hx = da(a, 0.5) * 2.2, hb = (b - 0.5) * 2; if (Math.abs(hx) < 0.36 && Math.abs(hb) < 0.2) { const d = Math.abs(Math.sin(hx * 40 + hb * 30)) * Math.abs(Math.sin(hx * 40 - hb * 30)); c = mx(c, K.jeansHi, 0.22 * (1 - sm(0.0, 0.25, d))); }
    /* seams: outer and inner with a stitched double line, centre fly and pocket on the hip */
    for (const s of [0.25, 0.75]) { const d = Math.abs(da(a, s)); c = mx(c, K.jeansLo, 0.6 * soft(d, 0.012)); c = mx(c, mx(K.jeansHi, [200, 170, 110], 0.25), 0.55 * (soft(Math.abs(d - 0.022), 0.007) * (0.6 + 0.4 * Math.sin(b * 900)))); }
    const pk = pd(a * 0.9, b, [[0.14, 0.0], [0.115, 0.07], [0.15, 0.15], [0.19, 0.17]]); c = mx(c, K.jeansLo, 0.45 * soft(pk, 0.008) * (b < 0.22 ? 1 : 0));
    c = mx(c, mx(K.jeansHi, [200, 170, 110], 0.25), 0.4 * soft(Math.abs(pk - 0.013), 0.005) * (b < 0.22 ? 1 : 0));
    /* stacked creases above the cuff: dark crease, lit lip */
    for (let k = 0; k < 5; k++) { const bb = 0.64 + 0.06 * k + 0.012 * Math.sin(th * 2 + k * 1.7) + 0.01 * Math.sin(th * 4 + k), d = Math.abs(b - bb), w = 0.35 + 0.65 * Math.max(0, Math.cos(th)); c = mx(c, K.jeansLo, soft(d, 0.011) * 0.4 * w); c = mx(c, K.jeansHi, soft(Math.abs(b - bb - 0.02), 0.014) * 0.26 * w * (1 - soft(d, 0.012))); }
    /* knee wrinkles */
    for (let k = 0; k < 3; k++) { const d = pd(da(a, 0) * 0.9, b, [[-0.14, 0.45 + 0.03 * k], [0, 0.465 + 0.03 * k], [0.14, 0.45 + 0.03 * k]]); c = mx(c, K.jeansLo, 0.3 * soft(d, 0.01) * Math.max(0, Math.cos(th))); }
    /* rolled cuff */
    const cb = 0.875; if (b > cb) { let r = mx(K.cuff, K.cuffLo, 0.35 * sm(cb, 1.0, b) + 0.25 * (0.5 - 0.5 * Math.cos(th))); r = mx(r, K.jeansLo, 0.4 * soft(Math.abs(b - cb), 0.012)); r = mx(r, mx(K.jeansHi, [220, 200, 150], 0.3), 0.35 * soft(Math.abs(b - cb - 0.05), 0.006) * (0.6 + 0.4 * Math.sin(a * 600))); r = mx(r, K.jeansLo, 0.5 * sm(0.96, 1.0, b)); c = r; }
    c = mx(c, K.jeansLo, 0.18 * (grain + 0.5)); c = mx(c, K.jeansHi, 0.05 * weave);
    return c.map((v) => Math.max(0, Math.min(255, v)));
  };
}
/* ---------------- hair: a along the lock (0 root .. 1 tip), b across (0..1). Warm brown with strand lines and a highlight band ---------------- */
export function hairTile(base, hi) {
  base = base || [66, 38, 26]; hi = hi || [176, 112, 66];
  return (a, b) => {
    const strand = 0.5 + 0.5 * Math.sin(b * Math.PI * 2 * 14 + 2 * vnoise(b * 7, a * 3) + a * 4), n = fbm(b * 30, a * 14) - 0.5;
    let c = mx(mx(base, [28, 16, 12], 0.65), base, sm(0.0, 0.6, a));                                       /* dark at the root */
    c = mx(c, hi, 0.75 * Math.exp(-Math.pow((a - 0.55) / 0.2, 2)) * (0.35 + 0.65 * strand));              /* highlight band with strand streaks */
    c = mx(c, [20, 12, 10], 0.35 * (1 - strand) * sm(0.2, 0.8, a));
    c = mx(c, hi, 0.2 * sm(0.8, 1.0, a) * strand);
    return c.map((v) => Math.max(0, Math.min(255, v * (1 + 0.14 * n))));
  };
}
/* ---------------- write painted rects into an RGBA buffer ---------------- */
export function paintRect(buf, name, fn, wrapPad = true) {
  const r = HT[name], SS = 2, aw = r.w - 2 * HM, ah = r.h - 2 * HM;
  for (let y = 0; y < r.h; y++) for (let x = 0; x < r.w; x++) { let s0 = 0, s1 = 0, s2 = 0; for (let sy = 0; sy < SS; sy++) for (let sx = 0; sx < SS; sx++) { const a = (x + (sx + 0.5) / SS - HM) / aw, b = Math.min(1.04, Math.max(-0.04, (y + (sy + 0.5) / SS - HM) / ah)), c = fn(a, b); s0 += c[0]; s1 += c[1]; s2 += c[2]; } const o = ((r.y + y) * SIZE + r.x + x) * 4; buf[o] = s0 / (SS * SS); buf[o + 1] = s1 / (SS * SS); buf[o + 2] = s2 / (SS * SS); buf[o + 3] = 255; }
}

/* ---------------- almond eye: sclera, iris with limbal ring, pupil, two highlights, thick upper lid, soft lower lid ---------------- */
export function eyeAlmondTile(iris0, iris1) {
  return (a, b) => {
    const X = 2 * a - 1, Y = (0.5 - b) * 1.4, e = almond(Math.max(-1, Math.min(1, X))), inside = Y <= e.yu && Y >= e.yl && Math.abs(X) <= 1;
    if (!inside) return [30, 20, 18];
    const dU = e.yu - Y, dL = Y - e.yl; let c = [250, 249, 246];
    c = mx(c, [222, 216, 222], sm(0.35, 0.0, dU) * 0.55);                         /* soft shadow under the lid */
    c = mx(c, [236, 196, 190], sm(-0.7, -1.0, X) * 0.5);                          /* inner corner tint */
    const ix = X - 0.04, iy = Y + 0.0, ir = Math.hypot(ix, iy * 1.0);
    if (ir < 0.44) { const g = sm(-0.4, 0.35, iy); let ic = mx(iris1, iris0, g); ic = mx(ic, [26, 16, 14], sm(0.34, 0.44, ir) * 0.85); ic = mx(ic, [20, 12, 10], sm(0.2, -0.3, iy) * 0.3); c = mx(c, ic, sm(0.455, 0.43, ir)); if (ir < 0.19) c = [12, 8, 8]; }
    c = mx(c, [255, 255, 255], sm(0.1, 0.085, Math.hypot(X + 0.12, Y - 0.12)));  /* big highlight */
    c = mx(c, [255, 255, 255], sm(0.045, 0.035, Math.hypot(X - 0.14, Y + 0.14)) * 0.95);
    const lidT = 0.1 + 0.05 * (1 - Math.abs(X)) + 0.03 * sm(0.3, 1.0, X);          /* thicker toward the outer corner */
    c = mx(c, [30, 18, 16], sm(lidT + 0.02, lidT - 0.02, dU));
    c = mx(c, [96, 64, 56], 0.6 * sm(0.07, 0.0, dL));
    return c;
  };
}
