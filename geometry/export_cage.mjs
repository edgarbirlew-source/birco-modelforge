// Writes the fender_FL cage (game frame) + crease rows + params as JSON for the Blender worker.
// Usage: node geometry/export_cage.mjs out.json [params.json]
import { writeFileSync, readFileSync } from 'node:fs';
import * as F from '../studio/fender_cage.mjs';
const p = { ...F.defaults(), ...(process.argv[3] ? JSON.parse(readFileSync(process.argv[3], 'utf8')) : {}) };
const G = F.cageGame(p);
const level = 2;
const sub = F.subdivide(G, level);
writeFileSync(process.argv[2] || 'cage.json', JSON.stringify({
  component: F.COMPONENT, params: p, rows: F.ROWS, creaseRows: F.CREASE_ROWS, corners: F.cornerVerts(), cage: G,
  sockets: F.SOCKETS(p), preview_level: level,
  preview_grid: sub.grid, metrics_preview: F.measure(p, sub),
}, null, 1));
console.log('cage', G.length, 'x', G[0].length, 'written');
