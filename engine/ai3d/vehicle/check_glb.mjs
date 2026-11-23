// bun check_glb.mjs <repo> <glb> [W] : load a vehicle GLB through the game's own parseGLB + fitModel (texture decode stubbed)
const [repo, file, Wover] = process.argv.slice(2);
globalThis.createImageBitmap = async () => ({ width: 2048, height: 2048 });
globalThis.OffscreenCanvas = class { constructor(w, h) { this.w = w; this.h = h; } getContext() { const w = this.w, h = this.h; return { drawImage() {}, getImageData: () => ({ data: new Uint8ClampedArray(w * h * 4).fill(128) }) }; } };
const { parseGLB, fitModel, readGLB } = await import(repo + '/src/glb.js');
const { VEHICLES } = await import(repo + '/src/vehicles.js');
const fs = await import('fs'); const buf = fs.readFileSync(file); const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const sp = { ...VEHICLES['02_supercar'] }; if (Wover) sp.W = +Wover;
const g = readGLB(ab); console.log('bytes', buf.length, 'extUsed', g.json.extensionsUsed || [], 'materials', (g.json.materials || []).map(m => m.name));
const parts = await parseGLB(ab); const m = fitModel(parts, sp);
const { STRIDE } = await import(repo + '/src/geom.js'); const cls = {}; const bv = m.body.v; for (let k = 0; k < bv.length; k += STRIDE) { const c = Math.floor(bv[k + 9] / 2 + .001); cls[c] = (cls[c] || 0) + 1; }
let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let k = 0; k < bv.length; k += STRIDE) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], bv[k + c]); hi[c] = Math.max(hi[c], bv[k + c]); }
console.log(JSON.stringify({ parts: parts.map(p => p.name + (p.wheel ? '(wheel)' : '')), tris: Math.round(m.tris), bodyTris: m.body.i.length / 3, bodyTex: !!m.body.tex, pm: m.body.pm.reduce((a, b) => a + b, 0), vcount: bv.length / STRIDE, classes: cls, size: m.size.map(x => +x.toFixed(3)), scale: +m.scale.toFixed(4), fit: m.fit, bodyLo: lo.map(x => +x.toFixed(3)), bodyHi: hi.map(x => +x.toFixed(3)),
  wheels: m.wheels.map(w => ({ n: w.name, x: +w.x.toFixed(3), y: +w.y.toFixed(3), z: +w.z.toFixed(3), r: +w.r.toFixed(3), bottom: +(w.y - w.r).toFixed(3), tris: w.i.length / 3, tex: !!w.tex })) }, null, 1));
