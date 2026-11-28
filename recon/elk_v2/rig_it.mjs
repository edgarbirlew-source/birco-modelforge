import { readFileSync, writeFileSync } from 'node:fs';
import { rigModel } from '/home/claude/birco-modelforge/host/rig.mjs';
const [inp, out] = process.argv.slice(2);
const r = await rigModel(readFileSync(inp), { kind: 'creature', title: 'Elk' });
console.log(JSON.stringify({ changed: r.changed, type: r.type, clips: r.clips, facing: r.facing, seconds: r.seconds, checks: r.checks, notDone: r.notDone }, null, 1));
if (r.changed) writeFileSync(out, r.bytes);
