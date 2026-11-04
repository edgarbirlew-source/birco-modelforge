// Runs the game's own GLB parser (car-game src/glb.js, read-only) on a candidate file; nothing in the game is changed.
import fs from 'fs';
const G = await import('/home/claude/car-game/src/glb.js');
const V = await import('/home/claude/car-game/src/vehicles.js');
const file = process.argv[2];
const buf = fs.readFileSync(file); const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const sp = (V.VEHICLES || V.default || {})['20_edgars_f350'] || Object.values(V).find(x => x && x['20_edgars_f350'])?.['20_edgars_f350'];
const parts = await G.parseGLB(ab);
const m = G.fitModel(parts, sp || { L: 6.76, W: 2.44, H: 2.0 });
console.log(JSON.stringify({ file: file.split('/').pop(), parts: parts.length, wheels: m.wheels.map(w => ({ name: w.name, x: +w.x.toFixed(3), y: +w.y.toFixed(3), z: +w.z.toFixed(3), r: +w.r.toFixed(3) })), tris: m.tris, fused: m.fused, size: m.size.map(v => +v.toFixed(3)), scale: +m.scale.toFixed(4), fit: m.fit, specL: sp && sp.L }));
