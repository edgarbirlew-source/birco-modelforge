/* Reference-sheet intake. A sheet is four views in order:
   front, three-quarter, side, back. Layout `row` is 1×4. Layout `grid` is 2×2. */
import fs from 'node:fs';
import { decodePNG } from '../png.mjs';
import { VIEW_ORDER } from './camera.mjs';

function cornerColor(rgba, w, h) {
  return [rgba[0], rgba[1], rgba[2]];
}

function isBg(rgba, i, bg, tol) {
  return Math.abs(rgba[i] - bg[0]) <= tol && Math.abs(rgba[i + 1] - bg[1]) <= tol && Math.abs(rgba[i + 2] - bg[2]) <= tol;
}

export function contentBox(rgba, w, h, bg, tol = 12) {
  let x0 = w, y0 = h, x1 = -1, y1 = -1;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      if (isBg(rgba, i, bg, tol)) continue;
      if (x < x0) x0 = x;
      if (y < y0) y0 = y;
      if (x > x1) x1 = x;
      if (y > y1) y1 = y;
    }
  }
  if (x1 < 0) return { x0: 0, y0: 0, x1: w - 1, y1: h - 1, empty: true };
  return { x0, y0, x1, y1, empty: false };
}

function crop(src, sw, box) {
  const w = box.x1 - box.x0 + 1, h = box.y1 - box.y0 + 1;
  const rgba = Buffer.alloc(w * h * 4);
  for (let y = 0; y < h; y++) {
    src.copy(rgba, y * w * 4, ((box.y0 + y) * sw + box.x0) * 4, ((box.y0 + y) * sw + box.x0 + w) * 4);
  }
  return { rgba, width: w, height: h };
}

function resample(src, sw, sh, dw, dh) {
  const rgba = Buffer.alloc(dw * dh * 4);
  for (let y = 0; y < dh; y++) {
    const sy = Math.min(sh - 1, Math.floor((y + 0.5) * sh / dh));
    for (let x = 0; x < dw; x++) {
      const sx = Math.min(sw - 1, Math.floor((x + 0.5) * sw / dw));
      const s = (sy * sw + sx) * 4;
      const d = (y * dw + x) * 4;
      rgba[d] = src[s]; rgba[d + 1] = src[s + 1]; rgba[d + 2] = src[s + 2]; rgba[d + 3] = src[s + 3];
    }
  }
  return rgba;
}

export function splitSheet(image, layout = 'row') {
  const { width, height, rgba } = image;
  const panels = [];
  if (layout === 'row') {
    const pw = Math.floor(width / 4);
    for (let i = 0; i < 4; i++) panels.push(crop(rgba, width, { x0: i * pw, y0: 0, x1: (i + 1) * pw - 1, y1: height - 1 }));
  } else if (layout === 'grid') {
    const pw = Math.floor(width / 2), ph = Math.floor(height / 2);
    const spots = [[0, 0], [1, 0], [0, 1], [1, 1]];
    for (const [cx, cy] of spots) {
      panels.push(crop(rgba, width, { x0: cx * pw, y0: cy * ph, x1: (cx + 1) * pw - 1, y1: (cy + 1) * ph - 1 }));
    }
  } else throw new Error('layout ' + layout);
  const views = {};
  VIEW_ORDER.forEach((name, i) => { views[name] = panels[i]; });
  return views;
}

/** Trim each view to its painted pixels and scale them to one content height. */
export function alignViews(views, { tolerance = 12, contentHeight = 256 } = {}) {
  const trimmed = {};
  for (const name of VIEW_ORDER) {
    const v = views[name];
    const bg = cornerColor(v.rgba, v.width, v.height);
    const box = contentBox(v.rgba, v.width, v.height, bg, tolerance);
    trimmed[name] = { ...crop(v.rgba, v.width, box), background: bg };
  }
  const aligned = {};
  let maxH = 0;
  for (const name of VIEW_ORDER) maxH = Math.max(maxH, trimmed[name].height);
  for (const name of VIEW_ORDER) {
    const v = trimmed[name];
    const scale = contentHeight / v.height;
    const dw = Math.max(1, Math.round(v.width * scale));
    aligned[name] = {
      rgba: resample(v.rgba, v.width, v.height, dw, contentHeight),
      width: dw,
      height: contentHeight,
      background: v.background,
    };
  }
  return { views: aligned, contentHeight, pixelsPerContentHeight: contentHeight };
}

export function loadPngFile(path) {
  return decodePNG(fs.readFileSync(path));
}

export function loadSheetFile(path, layout = 'row') {
  return splitSheet(loadPngFile(path), layout);
}
