// Take the rig off a rigged GLB (skin, bones, body clips) so Rig it can rig it again from scratch with a newer template.
// The mouth survives: each point's share of the jaw bone becomes the _JAW attribute mouth.py made. Morph targets stay.
//   node tools/rig/strip.mjs rigged.glb out.glb
import { readFileSync, writeFileSync } from 'node:fs';
import { stripRig } from '../../host/rig-strip.mjs';
const [inp, out] = process.argv.slice(2);
const r = await stripRig(readFileSync(inp));
writeFileSync(out, r.bytes); console.log(JSON.stringify(r.info));
