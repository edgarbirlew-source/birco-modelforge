// Sprig textures for leaf cards: draws one real-proportion sprig (stem + leaves in the species outline from build.mjs)
// in greyscale on transparent background, so the per-vertex season colour tints it. Works with any 2D canvas context
// (browser canvas, OffscreenCanvas). Card uv: v = 0 stem end, v = 1 sprig tip.
import { LEAF_SHAPES, LOOK } from './build.mjs';
import { rng, hash } from './core.mjs';

export function drawSprig(ctx, size, speciesId) {
  const look = LOOK[speciesId] || { leaf: 'ovate', leaf_len: 0.08, sprig: 0.5 };
  const R = rng(hash('sprig:' + speciesId)); const W = size, Hh = size;
  ctx.clearRect(0, 0, W, Hh);
  // canvas y grows downward; uv v=0 is the bottom row in WebGL (flipY), so the stem starts at the bottom
  const px = m => (m / look.sprig) * Hh; // metres -> pixels along the sprig
  const leaf = (x, y, ang, len, g) => {
    const sh = LEAF_SHAPES[look.leaf] || LEAF_SHAPES.ovate; ctx.save(); ctx.translate(x, y); ctx.rotate(ang);
    ctx.beginPath(); sh.forEach(([u, v], i) => { const X = u * len, Y = -v * len; i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); }); ctx.closePath();
    const grd = ctx.createLinearGradient(-len * 0.3, 0, len * 0.3, 0); grd.addColorStop(0, `rgb(${g * 0.78},${g * 0.78},${g * 0.78})`); grd.addColorStop(0.5, `rgb(${g},${g},${g})`); grd.addColorStop(1, `rgb(${g * 0.86},${g * 0.86},${g * 0.86})`);
    ctx.fillStyle = grd; ctx.fill(); ctx.strokeStyle = `rgba(40,40,40,0.35)`; ctx.lineWidth = Math.max(1, len * 0.02); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -len * 0.95); ctx.strokeStyle = `rgba(${g * 1.15},${g * 1.15},${g * 1.15},0.6)`; ctx.lineWidth = Math.max(1, len * 0.025); ctx.stroke(); // midrib
    if (look.leaf !== 'small') for (let k = 1; k < 5; k++) { const y0 = -len * k / 5.5; for (const sgn of [-1, 1]) { ctx.beginPath(); ctx.moveTo(0, y0); ctx.lineTo(sgn * len * 0.18, y0 - len * 0.12); ctx.lineWidth = Math.max(0.8, len * 0.012); ctx.stroke(); } }
    ctx.restore();
  };
  if (look.leaf === 'needle') { // pine: bundles of long needles from a twig (fascicles of 3)
    ctx.strokeStyle = 'rgb(120,105,90)'; ctx.lineWidth = size * 0.02; ctx.beginPath(); ctx.moveTo(W / 2, Hh); ctx.lineTo(W / 2, Hh * 0.25); ctx.stroke();
    for (let k = 0; k < 70; k++) { const y = Hh * (0.95 - 0.7 * R.next()); const a = (R.next() - 0.5) * 2.4; const L = px(look.leaf_len) * (0.8 + 0.3 * R.next());
      const g = 170 + 70 * R.next(); ctx.strokeStyle = `rgb(${g},${g},${g})`; ctx.lineWidth = Math.max(1, size * 0.006); ctx.beginPath(); ctx.moveTo(W / 2, y); ctx.lineTo(W / 2 + Math.sin(a) * L, y - Math.cos(a) * L * 0.9); ctx.stroke(); }
    return;
  }
  // stem
  ctx.strokeStyle = 'rgb(110,100,90)'; ctx.lineWidth = Math.max(2, size * 0.012); ctx.beginPath(); ctx.moveTo(W / 2, Hh); ctx.quadraticCurveTo(W / 2 + size * 0.04, Hh * 0.5, W / 2, Hh * 0.08); ctx.stroke();
  const L = Math.min(px(look.leaf_len) * 1.1, size * 0.44); const n = Math.max(5, Math.round(Hh * 0.9 / (L * 0.38)));
  const opposite = speciesId === 'red_maple' || speciesId === 'flowering_dogwood';
  for (let k = 0; k < n; k++) { const t = k / n; const y = Hh * (0.92 - 0.82 * t); const xs = W / 2 + size * 0.04 * Math.sin(t * Math.PI);
    const sides = opposite ? [-1, 1] : [k % 2 ? 1 : -1];
    for (const sgn of sides) leaf(xs, y, sgn * (0.75 + 0.35 * R.next()) - 0.05, L * (0.75 + 0.35 * R.next()) * (0.7 + 0.3 * (1 - Math.abs(t - 0.6))), 205 + 50 * R.next()); }
  leaf(W / 2, Hh * 0.1, (R.next() - 0.5) * 0.3, L * 0.9, 230); // terminal leaf
}
