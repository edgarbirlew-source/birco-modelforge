/* Shared town atlas. Colours are the Lifeucate palette (chosen by eye from the approved style board).
   Patterns are invented and tileable. Nothing is traced or sampled from the board image.
   Layout: 8x8 tiles. glTF v=0 is the bottom of the image. */
import fs from 'node:fs';
import path from 'node:path';
import { encodePNG } from './png.mjs';

export const ATLAS = 512;
export const GRID = 8;
const TILE = ATLAS / GRID;

export const TILES = {
  truckBlue: [0, 0], silver: [1, 0], coral: [2, 0], teal: [3, 0], cream: [4, 0], mustard: [5, 0], siding: [6, 0], white: [7, 0],
  brick: [0, 1], stone: [1, 1], shingle: [2, 1], clapboard: [3, 1], paver: [4, 1], plank: [5, 1], grass: [6, 1], asphalt: [7, 1],
  rubber: [0, 2], steel: [1, 2], charcoal: [2, 2], lamp: [3, 2], lampRed: [4, 2], interior: [5, 2], wood: [6, 2], woodDark: [7, 2],
  foliage: [0, 3], foliageLite: [1, 3], foliageDark: [2, 3], awning: [3, 3], awningCream: [4, 3], hydrant: [5, 3], flower: [6, 3], soil: [7, 3],
  navy: [0, 4], gold: [1, 4], shutter: [2, 4], bench: [3, 4], iron: [4, 4], pastry: [5, 4], warmWin: [6, 4], leaf: [7, 4],
};

const HEX = {
  truckBlue: 0x61889c, silver: 0xc5ccd4, coral: 0xe8765e, teal: 0x3f7578, cream: 0xf4e6cd, mustard: 0xfeb642, siding: 0xe5c895, white: 0xf7f1ea,
  brick: 0xc56b3e, mortar: 0xe4cba8, stone: 0xe9d8bc, shingle: 0x3c4456, clapboard: 0xe5c895, paver: 0xe0d2bf, plank: 0xcdb89a, grass: 0x6aa84a, grassDark: 0x4f8a3a, asphalt: 0x585d68,
  rubber: 0x2c3038, steel: 0xd5dae2, charcoal: 0x3a3d48, lamp: 0xffe2a8, lampRed: 0xd04545, interior: 0xf4c27a, wood: 0x9b6b3f, woodDark: 0x6b4528,
  foliage: 0x5da24c, foliageLite: 0x7cc060, foliageDark: 0x3d7a38, awning: 0xe36849, awningCream: 0xfbefe8, hydrant: 0xd0341d, flower: 0xf2a1b8, soil: 0x6b4a33,
  navy: 0x2d3e63, gold: 0xe0b04a, shutter: 0x2c3a4a, bench: 0x8a5a32, iron: 0x3a3f4a, pastry: 0xf2c9a0, warmWin: 0xffb15a, leaf: 0x4f9a46,
};

function rgb(hex) { return [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255]; }
function mix(a, b, t) { return a.map((v, i) => Math.round(v + (b[i] - v) * t)); }
function scale(a, k) { return a.map((v) => Math.max(0, Math.min(255, Math.round(v * k)))); }
function h21(i, j) {
  let n = Math.imul(i | 0, 374761393) + Math.imul(j | 0, 668265263);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}
const wrap = (t) => (t % 1 + 1) % 1;
const clamp01 = (t) => t < 0 ? 0 : t > 1 ? 1 : t;

function paint(hex) {
  const base = rgb(hex);
  return (u, v) => {
    const bulge = Math.sin(Math.min(Math.max(u, 0), 1) * Math.PI) * Math.sin(Math.min(Math.max(v, 0), 1) * Math.PI);
    const n = h21(Math.floor(wrap(u) * 8), Math.floor(wrap(v) * 8));
    return { rgb: scale(base, 0.94 + 0.08 * bulge + 0.03 * (n - 0.5)), h: 0.35 + 0.55 * bulge, rough: 0.46, metal: 0.04 };
  };
}
function flat(hex, rough, metal, h = 0.5) {
  const base = rgb(hex);
  return () => ({ rgb: base, h, rough, metal });
}
function brick(u, v) {
  u = wrap(u); v = wrap(v);
  const rows = 8, cols = 6;
  const row = Math.floor(v * rows);
  const bu = wrap(u + (row % 2) * 0.5);
  const col = Math.floor(bu * cols);
  const fu = (bu * cols) % 1, fv = (v * rows) % 1;
  const mortar = fu < 0.04 || fu > 0.96 || fv < 0.07 || fv > 0.93;
  const bulge = Math.sin(clamp01(fu) * Math.PI) * Math.sin(clamp01(fv) * Math.PI);
  const tint = (0.94 + 0.08 * h21(col + row * 3, row + 2)) * (0.93 + 0.1 * bulge);
  const base = mortar ? rgb(0xe4cba8) : scale(rgb(0xc56b3e), tint);
  return { rgb: base, h: mortar ? 0.18 : 0.48 + 0.45 * bulge, rough: mortar ? 0.9 : 0.68, metal: 0 };
}
function shingle(u, v) {
  u = wrap(u); v = wrap(v);
  const rows = 4;
  const row = Math.floor(v * rows);
  const su = wrap(u + (row % 2) * 0.5);
  const col = Math.floor(su * 2);
  const fu = (su * 2) % 1, fv = (v * rows) % 1;
  const gap = fu < 0.05 || fu > 0.96;
  const lip = fv < 0.16;
  const tint = 0.86 + 0.22 * h21(col + 2, row + 4);
  let c = scale(rgb(HEX.shingle), tint);
  if (gap) c = scale(c, 0.5);
  if (lip) c = scale(c, 0.42);
  return { rgb: c, h: lip || gap ? 0.2 : 0.55 + 0.35 * fv, rough: 0.74, metal: 0.02 };
}
function clapboard(u, v) {
  u = wrap(u); v = wrap(v);
  const rows = 6;
  const fv = (v * rows) % 1;
  const shade = fv < 0.22 ? 0.58 : 1.02;
  const grain = 0.97 + 0.04 * h21(Math.floor(u * 10), Math.floor(v * rows));
  return { rgb: scale(rgb(HEX.clapboard), shade * grain), h: 0.25 + 0.7 * fv, rough: 0.62, metal: 0 };
}
function paver(u, v) {
  u = wrap(u); v = wrap(v);
  const n = 3;
  const col = Math.floor(u * n), row = Math.floor(v * n);
  const fu = (u * n) % 1, fv = (v * n) % 1;
  const gap = fu < 0.06 || fv < 0.06 || fu > 0.95 || fv > 0.95;
  const tint = 0.92 + 0.12 * h21(col, row);
  const c = gap ? rgb(0xcbbfaa) : scale(rgb(HEX.paver), tint);
  return { rgb: c, h: gap ? 0.15 : 0.6, rough: 0.86, metal: 0 };
}
function plank(u, v) {
  u = wrap(u); v = wrap(v);
  const rows = 5;
  const row = Math.floor(v * rows);
  const fv = (v * rows) % 1;
  const gap = fv < 0.06 || fv > 0.96;
  const tint = 0.88 + 0.2 * h21(row, 2);
  const grain = 0.94 + 0.08 * h21(Math.floor(u * 16), row);
  const c = gap ? rgb(0x6b4528) : scale(rgb(HEX.plank), tint * grain);
  return { rgb: c, h: gap ? 0.15 : 0.55 + 0.15 * h21(Math.floor(u * 8), row), rough: 0.7, metal: 0 };
}
function grass(u, v) {
  u = wrap(u); v = wrap(v);
  const n = h21(Math.floor(u * 8), Math.floor(v * 8)) * 0.55 + h21(Math.floor(u * 16) + 3, Math.floor(v * 16)) * 0.45;
  const c = mix(rgb(HEX.grassDark), rgb(HEX.grass), n);
  return { rgb: c, h: 0.35 + 0.4 * n, rough: 0.9, metal: 0 };
}
function foliage(hex) {
  const base = rgb(hex);
  return (u, v) => {
    const n = h21(Math.floor(wrap(u) * 6), Math.floor(wrap(v) * 6));
    return { rgb: scale(base, 0.9 + 0.16 * n), h: 0.4 + 0.35 * n, rough: 0.82, metal: 0 };
  };
}
function noisy(hex, rough, metal) {
  const base = rgb(hex);
  return (u, v) => {
    const n = h21(Math.floor(wrap(u) * 8), Math.floor(wrap(v) * 8));
    return { rgb: scale(base, 0.92 + 0.1 * n), h: 0.45 + 0.2 * n, rough, metal };
  };
}

const PATTERNS = {
  truckBlue: paint(HEX.truckBlue), silver: paint(HEX.silver), coral: paint(HEX.coral), teal: paint(HEX.teal),
  cream: paint(HEX.cream), mustard: paint(HEX.mustard), siding: paint(HEX.siding), white: paint(HEX.white),
  brick, stone: noisy(HEX.stone, 0.78, 0), shingle, clapboard, paver, plank, grass, asphalt: noisy(HEX.asphalt, 0.92, 0),
  rubber: flat(HEX.rubber, 0.94, 0, 0.4), steel: paint(HEX.steel), charcoal: flat(HEX.charcoal, 0.7, 0.02, 0.35),
  lamp: flat(HEX.lamp, 0.35, 0, 0.8), lampRed: flat(HEX.lampRed, 0.4, 0, 0.7), interior: flat(HEX.interior, 0.65, 0, 0.55),
  wood: plank, woodDark: noisy(HEX.woodDark, 0.72, 0),
  foliage: foliage(HEX.foliage), foliageLite: foliage(HEX.foliageLite), foliageDark: foliage(HEX.foliageDark),
  awning: paint(HEX.awning), awningCream: paint(HEX.awningCream), hydrant: paint(HEX.hydrant), flower: paint(HEX.flower), soil: noisy(HEX.soil, 0.9, 0),
  navy: paint(HEX.navy), gold: paint(HEX.gold), shutter: paint(HEX.shutter), bench: paint(HEX.bench), iron: noisy(HEX.iron, 0.45, 0.55),
  pastry: paint(HEX.pastry), warmWin: flat(HEX.warmWin, 0.4, 0, 0.7), leaf: foliage(HEX.leaf),
};

function patternAt(col, row) {
  const name = Object.keys(TILES).find((k) => TILES[k][0] === col && TILES[k][1] === row);
  return PATTERNS[name] || flat(HEX.cream, 0.6, 0);
}
function sample(col, row, u, v) {
  return patternAt(col, row)(wrap(u), wrap(v));
}

export function uvRect(name) {
  const spot = TILES[name];
  if (!spot) throw new Error('unknown atlas tile ' + name);
  const [c, r] = spot;
  const pad = 1.5 / ATLAS;
  const u0 = c / GRID + pad, u1 = (c + 1) / GRID - pad;
  // glTF UV (0, 0) is the top-left of the image.
  const v0 = r / GRID + pad, v1 = (r + 1) / GRID - pad;
  return { u0, v0, u1, v1 };
}

function fill(size, pattern, col, row) {
  const rgbBuf = Buffer.alloc(size * size * 3);
  const nrm = Buffer.alloc(size * size * 3);
  const orm = Buffer.alloc(size * size * 3);
  const e = 1 / size;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = (x + 0.5) / size, v = 1 - (y + 0.5) / size;
      const s = pattern(u, v);
      const i = (y * size + x) * 3;
      rgbBuf[i] = s.rgb[0]; rgbBuf[i + 1] = s.rgb[1]; rgbBuf[i + 2] = s.rgb[2];
      const hL = pattern(u - e, v).h, hR = pattern(u + e, v).h, hD = pattern(u, v - e).h, hU = pattern(u, v + e).h;
      let nx = -(hR - hL) * 2.4, ny = -(hU - hD) * 2.4, nz = 1;
      const len = Math.hypot(nx, ny, nz) || 1;
      nx /= len; ny /= len; nz /= len;
      nrm[i] = Math.round((nx * 0.5 + 0.5) * 255);
      nrm[i + 1] = Math.round((ny * 0.5 + 0.5) * 255);
      nrm[i + 2] = Math.round((nz * 0.5 + 0.5) * 255);
      orm[i] = 255;
      orm[i + 1] = Math.round(Math.min(1, Math.max(0, s.rough)) * 255);
      orm[i + 2] = Math.round(Math.min(1, Math.max(0, s.metal)) * 255);
    }
  }
  return { rgb: rgbBuf, nrm, orm, col, row };
}

let cached = null;
export function atlasImages() {
  if (cached) return cached;
  const rgbBuf = Buffer.alloc(ATLAS * ATLAS * 3);
  const nrm = Buffer.alloc(ATLAS * ATLAS * 3);
  const orm = Buffer.alloc(ATLAS * ATLAS * 3);
  for (let row = 0; row < GRID; row++) {
    for (let col = 0; col < GRID; col++) {
      const tile = fill(TILE, (u, v) => sample(col, row, u, v), col, row);
      for (let y = 0; y < TILE; y++) {
        for (let x = 0; x < TILE; x++) {
          const s = (y * TILE + x) * 3;
          const d = ((row * TILE + y) * ATLAS + col * TILE + x) * 3;
          rgbBuf[d] = tile.rgb[s]; rgbBuf[d + 1] = tile.rgb[s + 1]; rgbBuf[d + 2] = tile.rgb[s + 2];
          nrm[d] = tile.nrm[s]; nrm[d + 1] = tile.nrm[s + 1]; nrm[d + 2] = tile.nrm[s + 2];
          orm[d] = tile.orm[s]; orm[d + 1] = tile.orm[s + 1]; orm[d + 2] = tile.orm[s + 2];
        }
      }
    }
  }
  cached = {
    albedo: encodePNG(ATLAS, ATLAS, rgbBuf),
    normal: encodePNG(ATLAS, ATLAS, nrm),
    orm: encodePNG(ATLAS, ATLAS, orm),
  };
  return cached;
}

const TILEABLE = ['brick', 'shingle', 'clapboard', 'paver', 'plank', 'grass'];
export function writeTileTextures(dir) {
  fs.mkdirSync(dir, { recursive: true });
  const size = 256;
  for (const name of TILEABLE) {
    const [col, row] = TILES[name];
    const img = fill(size, (u, v) => sample(col, row, u, v));
    fs.writeFileSync(path.join(dir, name + '.png'), encodePNG(size, size, img.rgb));
    fs.writeFileSync(path.join(dir, name + '-normal.png'), encodePNG(size, size, img.nrm));
  }
  return TILEABLE;
}
