// Rig a kid avatar made by tools/kid_avatar_v3.py with the app's own Rig it (humanoid, extended clips).
// Usage: node tools/kid_avatar_rig.mjs <in.glb> <out.glb> [title]
import { readFile, writeFile } from 'node:fs/promises';
import { rigModel } from '../host/rig.mjs';
const [, , inp, out, title = 'Kid avatar'] = process.argv;
const r = await rigModel(await readFile(inp), { kind: 'character', title, extended: true, as: 'humanoid' });
if (!r.changed) { console.error('not rigged', JSON.stringify(r.notDone)); process.exit(1); }
await writeFile(out, r.bytes);
console.log(JSON.stringify({ type: r.type, clips: r.clips, checks: r.checks }, null, 1));
