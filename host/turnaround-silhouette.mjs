import { readFile } from 'node:fs/promises';

const opts = { limitInputPixels: 24_000_000, failOn: 'error' };
const EDGE = 1536;
const ALPHA = 80;

function prominentFigure(alpha, w, h) {
  const visited = new Uint8Array(alpha.length);
  const queue = new Int32Array(alpha.length);
  const figures = [];
  let count = 0;
  for (let start = 0; start < alpha.length; start++) {
    if (visited[start] || alpha[start] < ALPHA) continue;
    let head = 0, end = 1, l = w, t = h, r = -1, b = -1;
    visited[start] = 1;
    queue[0] = start;
    const visit = i => {
      if (!visited[i] && alpha[i] >= ALPHA) {
        visited[i] = 1;
        queue[end++] = i;
      }
    };
    while (head < end) {
      const i = queue[head++], x = i % w, y = (i / w) | 0;
      if (x < l) l = x;
      if (x > r) r = x;
      if (y < t) t = y;
      if (y > b) b = y;
      if (x > 0) visit(i - 1);
      if (x + 1 < w) visit(i + 1);
      if (y > 0) visit(i - w);
      if (y + 1 < h) visit(i + w);
    }
    count += end;
    const width = r - l + 1, height = b - t + 1;
    // Text, very wide overhead angles, and tiny scale marks are not candidates.
    if (height >= h * .14 && width >= w * .065 && width / height >= .19 &&
        width / height <= .80 && end >= w * h * .005)
      figures.push({ l, t, r: r + 1, b: b + 1, height, area: end, seed: start });
  }
  if (count > alpha.length * .7 || figures.length < 3) return null;
  figures.sort((a, b) => b.height - a.height);
  const [primary, next] = figures;
  const cx = (primary.l + primary.r) / (2 * w);
  // Only act on a visually distinctive, upper-center hero on a transparent sheet.
  // Human pose/frontness is still judged by all three image reviewers.
  if (primary.t > h * .24 || cx < .28 || cx > .72 ||
      primary.height < next.height * 1.25 || primary.area < next.area * 1.28 ||
      primary.l === 0 || primary.t === 0 || primary.r === w || primary.b === h)
    return null;
  // Recover the exact component, not just its rectangle: a loose label or ruler
  // mark can fall inside that rectangle, even when the crop itself is correct.
  const mask = new Uint8Array(alpha.length);
  mask[primary.seed] = 1;
  queue[0] = primary.seed;
  let head = 0, end = 1;
  const add = i => {
    if (!mask[i] && alpha[i] >= ALPHA) {
      mask[i] = 1;
      queue[end++] = i;
    }
  };
  while (head < end) {
    const i = queue[head++], x = i % w, y = (i / w) | 0;
    if (x > 0) add(i - 1);
    if (x + 1 < w) add(i + 1);
    if (y > 0) add(i - w);
    if (y + 1 < h) add(i + w);
  }
  return { ...primary, mask };
}

export async function isolateTurnaroundSilhouette(path) {
  // An optional no-cost alternative to another provider-drawn bounding box.
  // Never guess from RGB backgrounds, flattened uploads, or ambiguous layouts.
  try {
    const { default: sharp } = await import('sharp');
    const source = await readFile(path);
    const meta = await sharp(source, opts).metadata();
    if (!['png', 'webp'].includes(meta.format) || !meta.hasAlpha || (meta.pages || 1) !== 1) return null;

    const { data, info } = await sharp(source, opts).autoOrient()
      .resize(EDGE, EDGE, { fit: 'inside', withoutEnlargement: true })
      .toColourspace('srgb').ensureAlpha().raw().toBuffer({ resolveWithObject: true });
    const { width: w, height: h } = info;
    const alpha = new Uint8Array(w * h);
    for (let i = 0; i < alpha.length; i++) alpha[i] = data[i * 4 + 3];
    const p = prominentFigure(alpha, w, h);
    if (!p) return null;
    const width = p.r - p.l, height = p.b - p.t;
    const px = Math.ceil(width * .05), py = Math.ceil(height * .05);
    const paddedW = width + 2 * px, paddedH = height + 2 * py;
    const isolated = Buffer.alloc(paddedW * paddedH * 3, 255);
    for (let y = p.t - 1; y <= p.b; y++) for (let x = p.l - 1; x <= p.r; x++) {
      const i = y * w + x;
      // Keep natural antialiasing adjacent to the component without including
      // detached opaque objects. The extra row/column is in the white padding.
      if (!p.mask[i] && !(alpha[i] < ALPHA &&
          (p.mask[i - 1] || p.mask[i + 1] || p.mask[i - w] || p.mask[i + w]))) continue;
      const dst = ((y - p.t + py) * paddedW + x - p.l + px) * 3;
      for (let c = 0; c < 3; c++) isolated[dst + c] = Math.round(255 + (data[i * 4 + c] - 255) * alpha[i] / 255);
    }
    return await sharp(isolated, { raw: { width: paddedW, height: paddedH, channels: 3 } })
      .jpeg({ quality: 94 }).toBuffer();
  } catch {
    return null;
  }
}
