// Photo preparation for builds (2026-11-28). Phone cameras usually save a photo sideways and add an EXIF note that
// says "turn me 90 degrees". Programs that ignore that note see the photo sideways: that is why the first Cohen avatar
// came out lying on its side. This module stands JPEG photos upright and makes them no larger than needed, so Claude
// (which picks the views) and the GPU builder both see the subject the way the owner took it.
// Pure JavaScript (jpeg-js), no native code. PNG and WebP are left as they are (screenshots carry no turn note).

export function jpegOrientation(buf) {
  if (!buf || buf.length < 4 || buf[0] !== 0xff || buf[1] !== 0xd8) return null;
  let i = 2;
  while (i + 4 <= buf.length) {
    if (buf[i] !== 0xff) return 1;
    const m = buf[i + 1], len = buf.readUInt16BE(i + 2);
    if (m === 0xda || m === 0xd9) return 1; // image data starts: no EXIF note
    if (m === 0xe1 && buf.toString('latin1', i + 4, i + 10) === 'Exif\0\0') {
      const t = i + 10; if (t + 8 > buf.length) return 1;
      const le = buf.toString('latin1', t, t + 2) === 'II';
      const u16 = o => le ? buf.readUInt16LE(o) : buf.readUInt16BE(o), u32 = o => le ? buf.readUInt32LE(o) : buf.readUInt32BE(o);
      const ifd = t + u32(t + 4); if (ifd + 2 > buf.length) return 1;
      const n = u16(ifd);
      for (let k = 0; k < n; k++) { const e = ifd + 2 + k * 12; if (e + 12 > buf.length) break;
        if (u16(e) === 0x0112) { const v = u16(e + 8); return v >= 1 && v <= 8 ? v : 1; } }
      return 1;
    }
    i += 2 + len;
  }
  return 1;
}

// Where output pixel (x, y) of the upright picture comes from in the stored picture (w x h).
const FROM = {
  1: (x, y) => [x, y], 2: (x, y, w) => [w - 1 - x, y], 3: (x, y, w, h) => [w - 1 - x, h - 1 - y], 4: (x, y, w, h) => [x, h - 1 - y],
  5: (x, y) => [y, x], 6: (x, y, w, h) => [y, h - 1 - x], 7: (x, y, w, h) => [w - 1 - y, h - 1 - x], 8: (x, y, w) => [w - 1 - y, x],
};

// Returns { buf, width, height, orientation, changed } with an upright JPEG no larger than maxSide, or the original
// bytes (changed: false) when nothing needs doing or the photo cannot be read.
// box: optional [x0, y0, x1, y1] as fractions of the upright picture; the photo is cut to it (the subject alone helps
// the builder's background removal when other people or things are in the room).
export async function uprightPhoto(buf, maxSide = 1600, box = null) {
  const o = jpegOrientation(buf);
  if (o == null) return { buf, changed: false, orientation: null };
  let jpeg; try { jpeg = (await import('jpeg-js')).default; } catch { return { buf, changed: false, orientation: o }; }
  let img; try { img = jpeg.decode(buf, { useTArray: true, formatAsRGBA: true, maxMemoryUsageInMB: 1024, maxResolutionInMP: 120 }); }
  catch { return { buf, changed: false, orientation: o }; }
  const w = img.width, h = img.height, swap = o >= 5;
  const fw = swap ? h : w, fh = swap ? w : h; // full upright size
  let cx = 0, cy = 0, uw = fw, uh = fh;
  const b = Array.isArray(box) && box.length === 4 && box.every(v => isFinite(v)) ? box.map(v => Math.min(1, Math.max(0, +v))) : null;
  if (b && b[2] - b[0] > 0.05 && b[3] - b[1] > 0.05 && (b[2] - b[0]) * (b[3] - b[1]) < 0.97) {
    cx = Math.floor(b[0] * fw); cy = Math.floor(b[1] * fh); uw = Math.max(1, Math.ceil(b[2] * fw) - cx); uh = Math.max(1, Math.ceil(b[3] * fh) - cy);
  }
  const r = Math.max(1, Math.max(uw, uh) / maxSide);
  if (o === 1 && r === 1 && uw === fw && uh === fh) return { buf, changed: false, orientation: o, width: w, height: h };
  const W = Math.max(1, Math.round(uw / r)), H = Math.max(1, Math.round(uh / r)), out = new Uint8Array(W * H * 4), src = img.data, from = FROM[o];
  for (let y = 0; y < H; y++) {
    const y0 = cy + Math.floor(y * r), y1 = Math.max(y0 + 1, Math.min(cy + uh, cy + Math.floor((y + 1) * r)));
    for (let x = 0; x < W; x++) {
      const x0 = cx + Math.floor(x * r), x1 = Math.max(x0 + 1, Math.min(cx + uw, cx + Math.floor((x + 1) * r)));
      let R = 0, G = 0, B = 0, n = 0;
      for (let yy = y0; yy < y1; yy++) for (let xx = x0; xx < x1; xx++) {
        const [sx, sy] = from(xx, yy, w, h), p = (sy * w + sx) * 4; R += src[p]; G += src[p + 1]; B += src[p + 2]; n++;
      }
      const q = (y * W + x) * 4; out[q] = R / n; out[q + 1] = G / n; out[q + 2] = B / n; out[q + 3] = 255;
    }
  }
  const enc = jpeg.encode({ data: out, width: W, height: H }, 90);
  return { buf: Buffer.from(enc.data), changed: true, orientation: o, width: W, height: H };
}
