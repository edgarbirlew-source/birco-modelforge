/* Garment surface detail shared by the ModelForge kit and the game: cloth folds, compression creases at the joint end of a sleeve or leg,
   gathered hems with a small flare, and baked darkening in the fold valleys (written to the vertex colour attribute).
   Works on any BufferGeometry whose axis is Y (torso shells, sleeves, trouser legs). Pure functions: no DOM, no game imports. */
const sst = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/* o: amp (metres of fold depth), joint: 'top' | 'bottom' | null (end where the limb bends), hem: 'top' | 'bottom' | null (open end), flare (metres), ph (phase), folds (0..2 density) */
export function foldShell(geo, o) {
  const p = geo.attributes.position, n = p.count; let y0 = 1e9, y1 = -1e9, hm = 0;
  for (let i = 0; i < n; i++) { const y = p.getY(i); if (y < y0) y0 = y; if (y > y1) y1 = y; hm = Math.max(hm, Math.hypot(p.getX(i), p.getZ(i))); }
  const span = Math.max(1e-6, y1 - y0), col = new Float32Array(n * 3), amp = o.amp || 0.01, dens = o.folds === undefined ? 1 : o.folds, ph = o.ph || 0;
  for (let i = 0; i < n; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), h = Math.hypot(x, z), tt = (y - y0) / span;
    const uj = o.joint === 'top' ? tt : o.joint === 'bottom' ? 1 - tt : 0, uh = o.hem === 'top' ? tt : o.hem === 'bottom' ? 1 - tt : 0;
    const gj = sst(0.5, 1, uj), gh = sst(0.78, 1, uh), th = Math.atan2(x, z), mid = Math.sin(Math.PI * Math.min(1, Math.max(0, tt)));
    const f1 = Math.sin(th * 2 + y * 38 / Math.max(0.2, span) * 0.5 + ph), f2 = Math.sin(th * 5 + ph * 1.7 + y * 60), f3 = Math.sin(y * (60 + 20 * dens) + th * 1.0 + ph);
    let d = amp * dens * (0.28 * f1 * mid + 0.55 * gj * (0.6 * f3 + 0.4 * f1) + 0.5 * gh * f2) + (o.flare || 0) * gh * gh;
    const m = Math.min(1, h / (hm * 0.45 + 1e-6)); if (h > 1e-6) { p.setX(i, x + (x / h) * d * m); p.setZ(i, z + (z / h) * d * m); }
    const valley = Math.max(0, -(0.28 * f1 * mid + 0.55 * gj * (0.6 * f3 + 0.4 * f1) + 0.5 * gh * f2)), c = 1 - Math.min(0.2, valley * 0.2 * dens) - 0.1 * gh;
    col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = c;
  }
  geo.setAttribute('color', new geo.attributes.position.constructor(col, 3)); p.needsUpdate = true; geo.computeVertexNormals(); return geo;
}
