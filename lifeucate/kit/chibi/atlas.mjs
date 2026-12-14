/* One shared 1024x1024 material atlas for every Lifeucate chibi character (all parts, all outfits, all skin and hair tones).
   Layout: rows 0..7 are 32 px flat swatches (palette cells, sampled at the cell centre), rows 8.. are painted 128 px tiles
   (eyes in four iris colours, plaid, floral, denim). Every character shares this one PNG, so a crowd costs one texture and one material.
   Pure Node (zlib only): no outside tools. */
import zlib from 'node:zlib';
export const SIZE = 1024, CELL = 32, COLS = SIZE / CELL;
const hex = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
export const SKIN = ['#f6d7c0', '#f1c5a5', '#e9b68f', '#dca37b', '#c98d66', '#b87a53', '#a46742', '#8e5535', '#774529', '#62371f', '#4d2b18', '#3b2012'];
const PAL = [];
SKIN.forEach((s, i) => PAL.push(['skin' + i, s]));
SKIN.forEach((s, i) => PAL.push(['blush' + i, '#' + mix(hex(s), [226, 112, 110], 0.38).map((v) => v.toString(16).padStart(2, '0')).join('')]));
SKIN.forEach((s, i) => PAL.push(['lip' + i, '#' + mix(hex(s), [150, 60, 62], 0.55).map((v) => v.toString(16).padStart(2, '0')).join('')]));
[['hair_black', '#1d1513'], ['hair_darkbrown', '#38221a'], ['hair_brown', '#5b3a26'], ['hair_auburn', '#8a3e20'], ['hair_ginger', '#c4602b'], ['hair_blonde', '#d9b46c'], ['hair_gray', '#bdb8b2'], ['hair_white', '#ece9e4'],
  ['green', '#4a6e55'], ['green_dark', '#34513f'], ['green_light', '#6c9276'], ['cream', '#efe6d2'], ['white', '#f5f2ec'], ['offwhite', '#e3ddd0'], ['denim', '#4e78a9'], ['denim_dark', '#3d628f'], ['denim_light', '#7fa4cd'],
  ['orange', '#e8782f'], ['orange_light', '#f4a15f'], ['purple', '#7b4bb3'], ['purple_dark', '#5a3592'], ['purple_light', '#a583d0'], ['gold', '#e3b23a'], ['rose', '#a8666f'], ['rose_dark', '#8a4f59'], ['rose_light', '#c98d93'],
  ['khaki', '#c7a878'], ['khaki_dark', '#a98a5c'], ['olive', '#6d7848'], ['olive_dark', '#555f37'], ['navy', '#2b3659'], ['navy_dark', '#1d2542'], ['scrub', '#3f77cc'], ['scrub_dark', '#2f5ea8'], ['scrub_light', '#6a9be0'],
  ['hivis', '#f48a1f'], ['silver', '#d6dadd'], ['grey', '#6b707a'], ['grey_light', '#9a9fa8'], ['charcoal', '#3a3d46'], ['black', '#1b191a'], ['hat_yellow', '#f3c21f'], ['hat_yellow_dark', '#cf9f10'],
  ['leather', '#7b4e2e'], ['leather_dark', '#573620'], ['boot_tan', '#b78443'], ['straw', '#dcbb74'], ['straw_dark', '#b8914d'], ['red', '#b6322c'], ['red_dark', '#8a2420'], ['teal', '#2f9a97'], ['sole', '#f1ecdf'], ['sole_grey', '#cfc9ba'],
  ['mouth', '#5a1f22'], ['tongue', '#d56f72'], ['teeth', '#fbf8f0'], ['iris_stethoscope', '#2a2c30'], ['metal', '#9aa0a8'], ['metal_dark', '#6a7078'], ['pink', '#e88aa2'], ['sky', '#8ec5ee'], ['yellow', '#f4d03f'], ['brown', '#6a4529'], ['pure', '#ffffff']].forEach(([n, h]) => PAL.push([n, h]));
export const PALETTE = PAL; const CELLIDX = new Map(PAL.map((p, i) => [p[0], i]));
if (PAL.length > COLS * 8) throw new Error('palette too large for 8 swatch rows');
export const cellUV = (name) => { const i = CELLIDX.get(name); if (i === undefined) throw new Error('unknown palette cell ' + name); return [((i % COLS) * CELL + CELL / 2) / SIZE, (Math.floor(i / COLS) * CELL + CELL / 2) / SIZE]; };
export const TILE = 128, TILE_Y0 = 256;
export const TILES = ['eye_brown', 'eye_green', 'eye_hazel', 'eye_blue', 'plaid_red', 'floral_cream', 'denim_weave', 'stripe_orange'];
export const tileRect = (name) => { const i = TILES.indexOf(name); if (i < 0) throw new Error('unknown tile ' + name); return { x: (i % 8) * TILE, y: TILE_Y0 + Math.floor(i / 8) * TILE }; };
/* tile UV for unit coordinates (a, b) in 0..1, inset 3 px from the tile border so mipmaps never bleed */
export const tileUV = (name, a, b) => { const r = tileRect(name), m = 3, s = TILE - 2 * m; return [(r.x + m + a * s) / SIZE, (r.y + m + b * s) / SIZE]; };
const rgb = (n) => hex(PAL[CELLIDX.get(n)][1]);
function paintTile(buf, name, fn) { const r = tileRect(name), SS = 3; for (let y = 0; y < TILE; y++) for (let x = 0; x < TILE; x++) { let a = [0, 0, 0]; for (let sy = 0; sy < SS; sy++) for (let sx = 0; sx < SS; sx++) { const c = fn((x + (sx + 0.5) / SS) / TILE, (y + (sy + 0.5) / SS) / TILE); a[0] += c[0]; a[1] += c[1]; a[2] += c[2]; } const o = ((r.y + y) * SIZE + r.x + x) * 4; buf[o] = a[0] / (SS * SS); buf[o + 1] = a[1] / (SS * SS); buf[o + 2] = a[2] / (SS * SS); buf[o + 3] = 255; } }
const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function eye(iris0, iris1) {
  const lid = [34, 20, 18];
  return (u, v) => {
    const x = (u - 0.5) * 2, y = (v - 0.5) * 2, r = Math.hypot(x, y); if (r > 1) return lid;
    const thick = 0.1 + 0.18 * sm(0.1, -0.9, y); if (r > 1 - thick) return lid;
    let c = [250, 250, 250]; const top = sm(-0.2, -0.85, y); c = mix(c, [196, 190, 200], top * 0.7);
    const ix = x, iy = y - 0.1, ir = Math.hypot(ix, iy);
    if (ir < 0.64) { const g = sm(-0.55, 0.6, iy); c = mix(mix(iris0, iris1, g), [30, 18, 14], sm(0.5, 0.64, ir) * 0.85); c = mix(c, [18, 12, 12], sm(0.7, -0.55, iy) * 0.35); if (ir < 0.3) c = [14, 10, 10]; }
    const h1 = Math.hypot(x + 0.24, y + 0.24); if (h1 < 0.17) c = [255, 255, 255]; const h2 = Math.hypot(x - 0.24, y - 0.3); if (h2 < 0.075) c = [255, 255, 255];
    return c;
  };
}
function plaid(u, v) { const a = Math.abs(Math.sin(u * Math.PI * 8)), b = Math.abs(Math.sin(v * Math.PI * 8)); let c = rgb('red'); c = mix(c, rgb('red_dark'), sm(0.55, 0.95, 1 - a) * 0.8); c = mix(c, rgb('red_dark'), sm(0.55, 0.95, 1 - b) * 0.8); c = mix(c, rgb('cream'), (sm(0.97, 1, a) + sm(0.97, 1, b)) * 0.35); c = mix(c, rgb('black'), sm(0.9, 1, 1 - a) * sm(0.9, 1, 1 - b) * 0.5); return c; }
function floral(u, v) {
  let c = rgb('cream'); const g = 2; // 2x2 repeat, offset second row
  for (const [ox, oy, col] of [[0.25, 0.25, 'orange'], [0.75, 0.75, 'orange'], [0.75, 0.25, 'rose_light'], [0.25, 0.75, 'rose_light']]) {
    let dx = (((u * 3 - ox + 3.5) % 1) + 1) % 1 - 0.5, dy = (((v * 3 - oy + 3.5) % 1) + 1) % 1 - 0.5; const r = Math.hypot(dx, dy), a = Math.atan2(dy, dx), pet = 0.17 + 0.07 * Math.cos(a * 5);
    if (r < pet) c = rgb(col); if (r < 0.05) c = rgb('yellow');
    const lx = (((u * 3 - ox - 0.2 + 3.5) % 1) + 1) % 1 - 0.5, ly = (((v * 3 - oy + 0.17 + 3.5) % 1) + 1) % 1 - 0.5; if (Math.hypot(lx / 1.7, ly) < 0.05) c = rgb('green_light');
  }
  return c;
}
function denim(u, v) { const w = ((Math.floor(u * 64) + Math.floor(v * 64)) % 2) ? 1 : 0.95, n = 0.96 + 0.08 * Math.sin(u * 190 + v * 40) * Math.sin(v * 170); return rgb('denim').map((q) => Math.min(255, q * w * n)); }
function stripe(u, v) { return Math.floor(v * 8) % 2 ? rgb('orange') : rgb('cream'); }
import { paintRect, torsoTile, sleeveTile, jeansTile, hairTile, eyeAlmondTile } from './paint.mjs';
export function buildAtlas() {
  const buf = new Uint8Array(SIZE * SIZE * 4); for (let i = 0; i < buf.length; i += 4) { buf[i] = 236; buf[i + 1] = 236; buf[i + 2] = 236; buf[i + 3] = 255; }
  PAL.forEach(([, h], i) => { const c = hex(h), x0 = (i % COLS) * CELL, y0 = Math.floor(i / COLS) * CELL; for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { const o = ((y0 + y) * SIZE + x0 + x) * 4; buf[o] = c[0]; buf[o + 1] = c[1]; buf[o + 2] = c[2]; buf[o + 3] = 255; } });
  paintTile(buf, 'eye_brown', eye([150, 92, 52], [88, 50, 28])); paintTile(buf, 'eye_green', eye([120, 168, 96], [52, 100, 62])); paintTile(buf, 'eye_hazel', eye([176, 140, 72], [104, 76, 40])); paintTile(buf, 'eye_blue', eye([120, 176, 226], [52, 100, 168]));
  paintTile(buf, 'plaid_red', plaid); paintTile(buf, 'floral_cream', floral); paintTile(buf, 'denim_weave', denim); paintTile(buf, 'stripe_orange', stripe);
  paintRect(buf, 'torso', torsoTile()); paintRect(buf, 'sleeve', sleeveTile()); paintRect(buf, 'jeans', jeansTile()); paintRect(buf, 'hair', hairTile()); paintRect(buf, 'eyea_brown', eyeAlmondTile([158, 98, 56], [84, 48, 28])); paintRect(buf, 'eyea_green', eyeAlmondTile([124, 172, 98], [50, 98, 60])); paintRect(buf, 'eyea_hazel', eyeAlmondTile([184, 146, 74], [100, 72, 38])); paintRect(buf, 'eyea_blue', eyeAlmondTile([126, 182, 230], [48, 98, 170]));
  return { width: SIZE, height: SIZE, rgba: buf };
}
function crcTable() { const t = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; }
const CT = crcTable(); const crc = (b) => { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CT[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
export function encodePNG({ width, height, rgba }) {
  const raw = Buffer.alloc((width * 4 + 1) * height); for (let y = 0; y < height; y++) { raw[y * (width * 4 + 1)] = 0; Buffer.from(rgba.buffer, rgba.byteOffset + y * width * 4, width * 4).copy(raw, y * (width * 4 + 1) + 1); }
  const chunk = (type, data) => { const l = Buffer.alloc(4); l.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(width, 0); ihdr.writeUInt32BE(height, 4); ihdr[8] = 8; ihdr[9] = 6;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}
