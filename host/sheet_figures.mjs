// Find the separate figures on a character or turnaround sheet from the pixels alone.
// Smooth backgrounds (white, a flat colour or a soft glow) have weak edges, while figures,
// captions and rulers have strong ones. Edge outlines are filled into solid blobs; blobs
// that look like captions, rulers or specks are dropped, and a caption touching the top or
// bottom of a figure is trimmed off at the narrow join. No network, no model coordinates.
const SIDE = 1024;

function fillHoles(mask, w, h) {
  // Background = empty pixels reachable from the border; any other empty pixel is inside a blob.
  const seen = new Uint8Array(mask.length), stack = [];
  const push = i => { if (!mask[i] && !seen[i]) { seen[i] = 1; stack.push(i); } };
  for (let x = 0; x < w; x++) { push(x); push((h - 1) * w + x); }
  for (let y = 0; y < h; y++) { push(y * w); push(y * w + w - 1); }
  while (stack.length) {
    const i = stack.pop(), x = i % w;
    if (x > 0) push(i - 1); if (x < w - 1) push(i + 1); if (i >= w) push(i - w); if (i < (h - 1) * w) push(i + w);
  }
  return mask.map((v, i) => v || !seen[i] ? 1 : 0);
}

function components(mask, w, h) {
  const label = new Int32Array(mask.length).fill(-1), out = [];
  for (let s = 0; s < mask.length; s++) {
    if (!mask[s] || label[s] >= 0) continue;
    const id = out.length, c = { id, minX: w, minY: h, maxX: 0, maxY: 0, area: 0 }, stack = [s];
    label[s] = id;
    while (stack.length) {
      const i = stack.pop(), x = i % w, y = (i - x) / w;
      c.area++;
      if (x < c.minX) c.minX = x; if (x > c.maxX) c.maxX = x; if (y < c.minY) c.minY = y; if (y > c.maxY) c.maxY = y;
      for (const j of [x > 0 ? i - 1 : -1, x < w - 1 ? i + 1 : -1, y > 0 ? i - w : -1, y < h - 1 ? i + w : -1])
        if (j >= 0 && mask[j] && label[j] < 0) { label[j] = id; stack.push(j); }
    }
    out.push(c);
  }
  return { label, blobs: out };
}

// A caption pill or name plate stuck to a figure is a short, evenly wide band at the very top
// or bottom of the blob that ends in a sudden drop in width. Hair, hats and raised hands
// start narrow, so they are left alone.
function trimCaption(c, label, w) {
  const rows = [];
  for (let y = c.minY; y <= c.maxY; y++) {
    let n = 0; for (let x = c.minX; x <= c.maxX; x++) if (label[y * w + x] === c.id) n++;
    rows.push(n);
  }
  const bh = rows.length, reach = Math.max(4, Math.floor(bh * 0.12));
  const band = order => {
    const first = rows[order[0]]; let peak = first, sum = first;
    for (let k = 1; k < Math.min(reach, order.length); k++) {
      const v = rows[order[k]];
      if (k >= 3 && v <= peak * 0.55) return first >= peak * 0.6 && sum / k >= peak * 0.75 ? k : 0;
      peak = Math.max(peak, v); sum += v;
    }
    return 0;
  };
  const top = band(rows.map((_, i) => i)), bottom = band(rows.map((_, i) => bh - 1 - i));
  if (!top && !bottom) return c;
  const minY = c.minY + top, maxY = c.maxY - bottom;
  let minX = c.maxX, maxX = c.minX;
  for (let y = minY; y <= maxY; y++) for (let x = c.minX; x <= c.maxX; x++)
    if (label[y * w + x] === c.id) { if (x < minX) minX = x; if (x > maxX) maxX = x; }
  return { ...c, minX, maxX, minY, maxY };
}

export async function sheetFigures(input) {
  const { default: sharp } = await import('sharp');
  const opts = { limitInputPixels: 24_000_000, failOn: 'error' };
  const meta = await sharp(input, opts).metadata();
  const W = meta.autoOrient?.width || meta.width, H = meta.autoOrient?.height || meta.height;
  if (!W || !H) return null;
  const { data, info } = await sharp(input, opts).autoOrient().flatten({ background: '#ffffff' })
    .resize(SIDE, SIDE, { fit: 'inside', withoutEnlargement: true }).blur(0.8).removeAlpha().raw()
    .toBuffer({ resolveWithObject: true });
  const w = info.width, h = info.height, ch = info.channels;
  const edge = new Uint8Array(w * h);
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    let g = 0;
    for (let c = 0; c < 3; c++) {
      const p = (yy, xx) => data[(yy * w + xx) * ch + c];
      const gx = p(y - 1, x + 1) + 2 * p(y, x + 1) + p(y + 1, x + 1) - p(y - 1, x - 1) - 2 * p(y, x - 1) - p(y + 1, x - 1);
      const gy = p(y + 1, x - 1) + 2 * p(y + 1, x) + p(y + 1, x + 1) - p(y - 1, x - 1) - 2 * p(y - 1, x) - p(y - 1, x + 1);
      g = Math.max(g, Math.abs(gx) + Math.abs(gy));
    }
    edge[y * w + x] = g > 96 ? 1 : 0;
  }
  const { label, blobs } = components(fillHoles(edge, w, h), w, h);
  const big = blobs.filter(c => c.area >= w * h * 0.0015).map(c => trimCaption(c, label, w))
    .map(c => ({ ...c, bw: c.maxX - c.minX + 1, bh: c.maxY - c.minY + 1 }));
  const tallest = Math.max(0, ...big.map(c => c.bh));
  // A figure is a solid blob of real height. Captions are wide and short; rulers are sparse.
  const figures = big.filter(c => c.bh >= Math.max(h * 0.08, tallest * 0.3) && c.bw >= w * 0.03 &&
    c.bw / c.bh <= 2.5 && c.area >= c.bw * c.bh * 0.2 && c.bw * c.bh < w * h * 0.6);
  const sx = W / w, sy = H / h;
  const kept = figures.sort((a, b) => (a.minY - b.minY) || (a.minX - b.minX)).slice(0, 24);
  const box = f => {
    const left = Math.max(0, Math.floor(f.minX * sx)), top = Math.max(0, Math.floor(f.minY * sy));
    return { left, top, width: Math.min(W, Math.ceil((f.maxX + 1) * sx)) - left, height: Math.min(H, Math.ceil((f.maxY + 1) * sy)) - top };
  };
  // Cut one figure out at full size. Anything inside its box that belongs to another blob
  // (a neighbour's hand, part of a caption, a ruler) is painted over with the box's own
  // background colour, so the reviewers and the GPU see one figure and no text.
  async function crop(i) {
    const f = kept[i], region = box(f), bw = f.maxX - f.minX + 1, bh = f.maxY - f.minY + 1;
    const overlay = Buffer.alloc(bw * bh * 4), bg = [];
    for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) {
      const l = label[(f.minY + y) * w + f.minX + x];
      if (l < 0 && (x === 0 || y === 0 || x === bw - 1 || y === bh - 1)) {
        const o = ((f.minY + y) * w + f.minX + x) * ch; bg.push([data[o], data[o + 1], data[o + 2]]);
      }
    }
    const mid = k => { const v = bg.map(p => p[k]).sort((a, b) => a - b); return v.length ? v[v.length >> 1] : 255; };
    const fill = [mid(0), mid(1), mid(2)];
    let painted = false;
    for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) {
      let foreign = false;
      for (let dy = -1; dy <= 1 && !foreign; dy++) for (let dx = -1; dx <= 1 && !foreign; dx++) {
        const yy = f.minY + y + dy, xx = f.minX + x + dx;
        if (yy < 0 || xx < 0 || yy >= h || xx >= w) continue;
        const l = label[yy * w + xx];
        foreign = l >= 0 && l !== f.id;
      }
      if (foreign) {
        const o = (y * bw + x) * 4; overlay[o] = fill[0]; overlay[o + 1] = fill[1]; overlay[o + 2] = fill[2]; overlay[o + 3] = 255; painted = true;
      }
    }
    let image = sharp(input, opts).autoOrient().flatten({ background: '#ffffff' }).extract(region);
    if (painted) {
      const patch = await sharp(overlay, { raw: { width: bw, height: bh, channels: 4 } })
        .resize(region.width, region.height, { fit: 'fill', kernel: 'nearest' }).png().toBuffer();
      image = sharp(await image.png().toBuffer()).composite([{ input: patch }]);
    }
    const sized = await image.resize(896, 896, { fit: 'inside', withoutEnlargement: true }).jpeg({ quality: 92 }).toBuffer();
    const border = Math.max(2, Math.round(Math.min(region.width, region.height) * 0.045));
    return await sharp(sized).extend({ top: border, bottom: border, left: border, right: border, background: '#ffffff' })
      .jpeg({ quality: 88 }).toBuffer();
  }
  return { width: W, height: H, figures: kept.map(box), crop };
}
