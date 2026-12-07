// Capture page maths (pure, tested in host/test-capture.mjs): where the phone's back camera points, how sharp a frame is,
// how much of the orbit is covered, and which frames become the front, right, back and left views for the builder.
const D = Math.PI / 180;

// W3C device orientation (alpha, beta, gamma, Z-X'-Y'') -> the back camera's direction: compass heading (degrees,
// clockwise, from whatever "north" the phone uses; only differences matter) and pitch (degrees, + = pointing up).
export function aim(alpha, beta, gamma) {
  if (![alpha, beta, gamma].every(Number.isFinite)) return null;
  const a = alpha * D, b = beta * D, g = gamma * D, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), cg = Math.cos(g), sg = Math.sin(g);
  const x = -(cg * sa * sb + ca * sg), y = -(sa * sg - ca * cg * sb), z = -(cb * cg);   // R * (0, 0, -1)
  return { heading: (Math.atan2(x, y) / D + 360) % 360, pitch: Math.asin(Math.max(-1, Math.min(1, z))) / D };
}

// Angle from the first frame, 0..360, clockwise seen from above. Walking towards the subject's right side gives 90.
export const rel = (h, h0) => ((h - h0) % 360 + 360) % 360;
export const gap = (a, b) => { const d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d; };

// Sharpness: variance of the Laplacian over the middle 60 % of a greyscale image (w x h, Uint8 or float).
export function sharpness(grey, w, h) {
  const x0 = Math.floor(w * 0.2), x1 = Math.ceil(w * 0.8), y0 = Math.floor(h * 0.2), y1 = Math.ceil(h * 0.8);
  let n = 0, sum = 0, sum2 = 0;
  for (let y = Math.max(1, y0); y < Math.min(h - 1, y1); y++) for (let x = Math.max(1, x0); x < Math.min(w - 1, x1); x++) {
    const i = y * w + x, l = grey[i - 1] + grey[i + 1] + grey[i - w] + grey[i + w] - 4 * grey[i];
    n++; sum += l; sum2 += l * l;
  }
  return n ? sum2 / n - (sum / n) ** 2 : 0;
}
export function greyOf(rgba, w, h) { const g = new Float32Array(w * h); for (let i = 0; i < w * h; i++) g[i] = 0.299 * rgba[i * 4] + 0.587 * rgba[i * 4 + 1] + 0.114 * rgba[i * 4 + 2]; return g; }
// How different two small greyscale thumbnails are (0 = the same picture): rejects a frame that repeats the last one.
export function differ(a, b) { if (!a || !b || a.length !== b.length) return 255; let s = 0; for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]); return s / a.length; }

// Rings: the low/level ring (pitch above -20 deg) and the high ring (looking down on the subject).
export const ringOf = pitch => (pitch < -20 ? 1 : 0);
export function coverage(frames, sectors = 36) {
  const rings = [new Array(sectors).fill(0), new Array(sectors).fill(0)];
  for (const f of frames) if (Number.isFinite(f.rel)) rings[ringOf(f.pitch ?? 0)][Math.floor(f.rel / (360 / sectors)) % sectors]++;
  return { rings, level: rings[0].filter(Boolean).length / sectors, high: rings[1].filter(Boolean).length / sectors };
}

// Should the auto shutter take this frame? Far enough round from every frame already taken in the same ring, or
// (2026-12-07 fix) the segment it falls in is still grey: a blurry or repeated frame that was skipped used to leave a
// gap between two photos less than a step apart, and walking back to it never filled it. A third of a step from any
// photo in the ring is still required, so it never takes the same picture twice.
export function wanted(frames, rel, pitch, step, sectors = 36) {
  const r = ringOf(pitch), same = frames.filter(f => ringOf(f.pitch ?? 0) === r && Number.isFinite(f.rel));
  if (!same.some(f => gap(f.rel, rel) < step)) return true;
  const sec = a => Math.floor(a / (360 / sectors)) % sectors;
  return !same.some(f => sec(f.rel) === sec(rel)) && !same.some(f => gap(f.rel, rel) < step / 3);
}

// The straight views for the multi-view builder: for each of front (0), right (90), back (180) and left (270), the
// sharpest level-ring frame within 25 deg. Frames without a compass reading are spread evenly in the order taken.
export const VIEW_AT = { front: 0, right: 90, back: 180, left: 270 };
export function pickViews(frames, tol = 25) {
  const n = frames.length, out = {};
  const pos = frames.map((f, i) => ({ ...f, i, at: Number.isFinite(f.rel) ? f.rel : (i / Math.max(1, n)) * 360 }));
  for (const [view, at] of Object.entries(VIEW_AT)) {
    const near = pos.filter(f => ringOf(f.pitch ?? 0) === 0 && gap(f.at, at) <= tol);
    if (near.length) out[view] = near.sort((a, b) => (b.sharp || 0) - (a.sharp || 0) || gap(a.at, at) - gap(b.at, at))[0].i;
  }
  return out;
}
