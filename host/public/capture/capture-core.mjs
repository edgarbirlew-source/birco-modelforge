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
const rOf = f => (f.ring === 0 || f.ring === 1 ? f.ring : ringOf(f.pitch ?? 0));   // the ring stored when the photo was taken, else from its pitch
export function coverage(frames, sectors = 36) {
  const rings = [new Array(sectors).fill(0), new Array(sectors).fill(0)];
  for (const f of frames) if (Number.isFinite(f.rel)) rings[rOf(f)][Math.floor(f.rel / (360 / sectors)) % sectors]++;
  return { rings, level: rings[0].filter(Boolean).length / sectors, high: rings[1].filter(Boolean).length / sectors };
}

// Should the auto shutter take this frame? Far enough round from every frame already taken in the same ring, or
// (2026-12-07 fix) the segment it falls in is still grey: a blurry or repeated frame that was skipped used to leave a
// gap between two photos less than a step apart, and walking back to it never filled it. A third of a step from any
// photo in the ring is still required, so it never takes the same picture twice.
export function wanted(frames, rel, pitch, step, sectors = 36, ring = ringOf(pitch)) {
  const r = ring, same = frames.filter(f => rOf(f) === r && Number.isFinite(f.rel));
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
    const near = pos.filter(f => rOf(f) === 0 && gap(f.at, at) <= tol);
    if (near.length) out[view] = near.sort((a, b) => (b.sharp || 0) - (a.sharp || 0) || gap(a.at, at) - gap(b.at, at))[0].i;
  }
  return out;
}

// ---- Live guidance (2026-12-08, after the truck scan: 72 photos, roof/hood/bed holes, no warning while scanning) ----

// Ring with a 5-degree dead band: the truck's first lap sat right on -20 degrees and its photos flipped between the two
// circles. Near the line the phone stays on the circle it was already filling.
export function ringAt(pitch, prev) {
  if (prev === 0 && pitch > -25) return 0;
  if (prev === 1 && pitch < -15) return 1;
  return ringOf(pitch);
}

// Pace: how fast the camera's direction is sweeping round (degrees per second), from timed compass samples
// [{t (ms), heading, pitch?}], over the last `win` ms. Walking speed is what blurs and spaces out photos.
// 2026-12-10 (coffee-table centrepiece: "kept telling me to slow down"): this used to add up every little wobble of the
// compass, so a hand shake or compass noise read as walking fast. Now it is the NET turn over the window (wobbles cancel
// out), and when the phone points almost straight down the compass heading means nothing, so the pace is not judged.
export function sweepRate(samples, win = 800) {
  if (samples.length < 2) return 0;
  const end = samples[samples.length - 1].t, use = samples.filter(s => s.t >= end - win);
  if (use.length < 2) return 0;
  if (use.some(s => Number.isFinite(s.pitch) && Math.abs(s.pitch) > 70)) return 0;
  let net = 0;
  for (let i = 1; i < use.length; i++) { const d = use[i].heading - use[i - 1].heading; net += ((d + 540) % 360) - 180; }
  const dt = (use[use.length - 1].t - use[0].t) / 1000;
  return dt > 0.05 ? Math.abs(net) / dt : 0;
}
// 'good' | 'slow' (slow down a little) | 'fast' (too fast: stop). Up to about 2 photo steps a second is fine
// (a full lap in 18 s or more at 10-degree steps). Loosened 2026-12-10: was 1.5 / 2.5 steps a second, and a soft live
// picture alone said slow down even when standing still (that is focus or a plain background, not speed).
export function pace(rate, step, blurRatio = 1) {
  if (rate > step * 3.5) return 'fast';
  if (rate > step * 2.2 || (blurRatio < 0.45 && rate > step)) return 'slow';
  return 'good';
}

// Missing stretches of one ring, as [from, to] degree pairs (to may pass 360), largest first.
export function missing(ringCounts, sectors = ringCounts.length) {
  const size = 360 / sectors, out = [];
  if (ringCounts.every(n => !n)) return [[0, 360]];
  let start = ringCounts.findIndex(n => n);   // walk from a filled segment so a gap over 0 degrees stays in one piece
  for (let k = 1, run = null; k <= sectors; k++) {
    const i = (start + k) % sectors;
    if (!ringCounts[i]) { if (run == null) run = start + k; }
    else if (run != null) { out.push([(run % sectors) * size, (run % sectors) * size + (start + k - run) * size]); run = null; }
  }
  return out.sort((a, b) => (b[1] - b[0]) - (a[1] - a[0]));
}
// The part of the subject a direction from the start looks at (0 = where you started, the front).
export function side(deg) {
  const names = ['front', 'front-right', 'right side', 'back-right', 'back', 'back-left', 'left side', 'front-left'];
  return names[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
}
export function describeGap([a, b]) { const w = Math.round(b - a); return w >= 350 ? 'all the way round' : `${side(a + (b - a) / 2)} (${w}°)`; }

// The nearest grey segment on the ring the phone is on, as a turn from where it points now: + = carry on in the
// direction of travel, - = go back. null when the ring is full. `dir` is +1 or -1 (which way they are walking).
export function nearestGap(ringCounts, at, dir = 1, sectors = ringCounts.length) {
  const size = 360 / sectors; let best = null;
  ringCounts.forEach((n, i) => { if (n) return; const mid = i * size + size / 2; let d = ((mid - at + 540) % 360) - 180;
    if (Math.abs(d) <= size / 2) d = 0; if (best == null || Math.abs(d) < Math.abs(best)) best = d; });
  return best == null ? null : best * (dir < 0 ? -1 : 1);
}

// A new photo that lands more than two steps from its neighbour in the same ring: the walker skipped past an angle.
export function skipped(frames, f, step) {
  const same = frames.filter(o => o !== f && rOf(o) === rOf(f) && Number.isFinite(o.rel));
  if (!same.length || !Number.isFinite(f.rel)) return 0;
  const last = same[same.length - 1], g = gap(last.rel, f.rel);
  return g > step * 2.2 && !same.some(o => gap(o.rel, f.rel) <= step * 1.5) ? Math.round(g) : 0;
}

// What a capture needs before it is worth building, by kind. Vehicles need the roof, hood and bed from above.
export const NEED = { person: { level: 0.9, high: 0.6 }, object: { level: 0.9, high: 0.75 }, vehicle: { level: 0.9, high: 0.8 }, scene: { level: 0.8, high: 0 } };

// The end-of-capture check: what was covered, what was not, in words, and whether it is ready to build.
export function summary(frames, mode = 'object', extra = {}) {
  const cov = coverage(frames), need = NEED[mode] || NEED.object, items = [];
  const hasCompass = frames.some(f => Number.isFinite(f.rel));
  const lv = missing(cov.rings[0]).filter(g => g[1] - g[0] >= 10), hi = missing(cov.rings[1]).filter(g => g[1] - g[0] >= 10);
  if (!hasCompass) items.push({ ok: false, text: 'This phone gave no compass readings, so ModelForge cannot tell which sides are covered. Check the photo strip: every side, and a lap from above.' });
  else {
    items.push(cov.level >= need.level ? { ok: true, text: `Around at chest height: ${Math.round(cov.level * 100)}% covered.` }
      : { ok: false, text: `Around at chest height: ${Math.round(cov.level * 100)}%. Missing: ${lv.slice(0, 3).map(describeGap).join(', ')}.` });
    if (need.high > 0) items.push(cov.high >= need.high ? { ok: true, text: `From above: ${Math.round(cov.high * 100)}% covered.` }
      : { ok: false, text: `From above: ${Math.round(cov.high * 100)}%. ` + (cov.high === 0 ? 'No photos from above yet' : 'Missing: ' + hi.slice(0, 3).map(describeGap).join(', ')) + '. ' +
        (mode === 'vehicle' ? 'Hold the phone over your head, higher than the roof, tilted down about 30°, and walk round again. Without this the roof, hood and bed come out with holes.' : 'Hold the phone up high, tilted down at least 20°, and walk round again.') });
  }
  if (extra.blurry > 3) items.push({ ok: false, text: `${extra.blurry} blurry frames were thrown away: you were moving fast. Slower is better.` });
  if (extra.skips) items.push({ ok: false, text: `${extra.skips} time${extra.skips > 1 ? 's' : ''} the phone jumped past an angle (shown as grey on the circles).` });
  const target = { person: 48, object: 48, vehicle: 72, scene: 60 }[mode] || 48;
  if (frames.length < target) items.push({ ok: false, text: `${frames.length} photos. Aim for at least ${target} for a ${mode === 'person' ? 'person' : mode}.` });
  const ready = hasCompass && cov.level >= need.level && cov.high >= need.high && frames.length >= Math.min(target, 24);
  return { ready, items, level: cov.level, high: cov.high };
}

// ---- Arrows and coverage paint (2026-12-10, Edgar: "colored arrows and even paint the image with what's covered") ----

// Which way to go next. at = where the camera is now (degrees from the start), ring = circle the phone is on,
// cov = coverage(), need = NEED[mode]. Walking to your LEFT round the subject makes the angle go up (clockwise from
// above), so a gap at a bigger angle is an arrow pointing left on screen.
// { kind: 'left'|'right'|'up'|'down'|'hold'|'done', deg, colour: 'green'|'orange'|'blue', text }
export function arrowFor(cov, at, ring, need = NEED.object, dir = 0) {
  const target = cov.level < need.level ? 0 : cov.high < need.high ? 1 : null;
  if (target == null) return { kind: 'done', deg: 0, colour: 'green', text: 'All covered' };
  if (ring !== target) return target === 1
    ? { kind: 'up', deg: 0, colour: 'blue', text: 'Raise the phone and tilt it down' }
    : { kind: 'down', deg: 0, colour: 'blue', text: 'Lower the phone to chest height' };
  if (!Number.isFinite(at)) return { kind: 'hold', deg: 0, colour: 'green', text: 'Hold steady' };
  const d = nearestGap(cov.rings[target], at, 1);
  if (d == null) return { kind: 'done', deg: 0, colour: 'green', text: 'This circle is full' };
  if (Math.abs(d) < 8) return { kind: 'hold', deg: 0, colour: 'green', text: 'Hold steady: new section' };
  const kind = d > 0 ? 'left' : 'right', back = dir !== 0 && Math.sign(d) !== Math.sign(dir);
  const deg = Math.round(Math.abs(d) / 5) * 5;
  return { kind, deg, colour: back ? 'orange' : 'green', text: (back ? 'Go back ' : 'Walk this way ') + deg + '°' };
}

// The coverage dome: every 10-degree section of both circles as a patch on a bowl drawn round the subject, seen from
// where the phone is now (the patches facing you are the side you are photographing). at = camera angle from the start,
// elev = how far the phone looks down (degrees, >= 0). Returns patches facing the camera, back to front, in a unit
// square (x right, y down, centre 0,0, radius 1), each { ring, i, pts: [[x,y]x4], depth }.
export const DOME_BANDS = [[2, 22], [26, 52]];   // elevation bands of the outer (chest height) and inner (from above) circles
export function domePatches(at, elev = 15, sectors = 36) {
  const E = Math.max(0, Math.min(80, elev)) * D, sE = Math.sin(E), cE = Math.cos(E), out = [];
  const proj = (phi, th) => {   // phi: angle round from the camera's own position; th: elevation
    const x = -Math.sin(phi) * Math.cos(th), y = Math.sin(th), z = Math.cos(phi) * Math.cos(th);
    return { x, y: -(y * cE - z * sE), depth: y * sE + z * cE };
  };
  DOME_BANDS.forEach(([lo, hi], ring) => {
    for (let i = 0; i < sectors; i++) {
      const a0 = (i * 360 / sectors - at) * D, a1 = ((i + 1) * 360 / sectors - at) * D;
      const c = [proj(a0, lo * D), proj(a1, lo * D), proj(a1, hi * D), proj(a0, hi * D)];
      const depth = c.reduce((s, p) => s + p.depth, 0) / 4;
      if (depth > -0.05) out.push({ ring, i, depth, pts: c.map(p => [p.x, p.y]) });
    }
  });
  return out.sort((a, b) => a.depth - b.depth);
}

// ---- Light, framing, plain surfaces and walk-round videos (2026-12-10, ideas taken from a Gemini scan brief) ----

// How well lit the live picture is, from a greyscale copy (0..255): 'dark' (too little light: photos blur and match
// badly), 'bright' (much of it burnt out to white, nothing to match there) or 'ok'.
export function light(grey) {
  let sum = 0, black = 0, white = 0; const n = grey.length || 1;
  for (let i = 0; i < grey.length; i++) { const v = grey[i]; sum += v; if (v < 25) black++; else if (v > 250) white++; }
  const mean = sum / n;
  return { mean, black: black / n, white: white / n, verdict: mean < 55 || black / n > 0.6 ? 'dark' : white / n > 0.25 ? 'bright' : 'ok' };
}

// Where the detail in the picture sits: the centre of the edge strength (Laplacian), x and y from 0 to 1. A subject
// drifting out of the picture pulls this to a side. off: 'left' | 'right' | 'up' | 'down' | null. A picture with almost no
// detail anywhere (plain wall, sky) says plain: true and no side, because its centre means nothing.
export function framing(grey, w, h) {
  let sx = 0, sy = 0, s = 0, n = 0;
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const i = y * w + x, l = Math.abs(grey[i - 1] + grey[i + 1] + grey[i - w] + grey[i + w] - 4 * grey[i]);
    n++; if (l < 8) continue;   // sensor noise
    sx += l * x; sy += l * y; s += l;
  }
  const strength = n ? s / n : 0;
  if (strength < 1.5) return { x: 0.5, y: 0.5, strength, plain: true, off: null };
  const x = sx / s / w, y = sy / s / h;
  const off = x < 0.25 ? 'left' : x > 0.75 ? 'right' : y < 0.22 ? 'up' : y > 0.78 ? 'down' : null;   // loose on purpose: a busy room behind also pulls it
  return { x, y, strength, plain: false, off };
}

// Featureless subjects (a plain white mug, a shiny car door, a smooth wall) give photogrammetry nothing to match: most
// photos then fail to line up and the GPU time is wasted. From the photo sharpness scores taken so far: 'plain' when
// even the sharp photos hold very little detail.
export function plainSubject(frames, floor = 30) {
  const s = frames.map(f => f.sharp).filter(Number.isFinite).sort((a, b) => a - b);
  if (s.length < 6) return false;
  return s[Math.floor(s.length * 0.75)] < floor;
}

// Walk-round video -> photos: frames are read `fps` times a second; in each window of one second / fps the sharpest one
// is kept, and kept frames softer than `soft` x the median sharpness are dropped (motion blur, Laplacian variance). At
// most `max` frames, evenly spread. samples: [{ t (seconds), sharp }] in time order. Returns the kept samples.
export function videoTimes(duration, fps = 2.5, per = 3, max = 200) {
  if (!(duration > 0)) return [];
  const n = Math.min(Math.max(1, Math.round(duration * fps)), max) * per, out = [];
  for (let i = 0; i < n; i++) out.push(Math.min(duration - 0.05, (i + 0.5) * duration / n));
  return out;
}
export function pickVideoFrames(samples, { fps = 2.5, soft = 0.45, max = 200 } = {}) {
  if (!samples.length) return [];
  const win = 1 / fps, best = new Map();
  for (const s of samples) { const k = Math.floor(s.t / win); const b = best.get(k); if (!b || s.sharp > b.sharp) best.set(k, s); }
  let kept = [...best.values()].sort((a, b) => a.t - b.t);
  const med = kept.map(s => s.sharp).sort((a, b) => a - b)[Math.floor(kept.length / 2)] || 0;
  kept = kept.filter(s => s.sharp >= med * soft);
  if (kept.length > max) { const step = kept.length / max; kept = Array.from({ length: max }, (_, i) => kept[Math.floor(i * step)]); }
  return kept;
}
