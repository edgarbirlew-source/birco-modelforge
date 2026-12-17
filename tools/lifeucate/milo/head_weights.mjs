// Step 1: weight-only head stabilization (copy of PR #757 host/rig-deformation.mjs, vendored here until it merges).
// Usage: node head_weights.mjs IN.glb OUT.glb LOWER_Y UPPER_Y   (Milo v5: 0.31 0.40, model units before scaling)
import fs from 'node:fs'; import {createHash} from 'node:crypto';
import {stabilizeHead} from './rig-deformation.mjs';
const [inp,out,lo,hi]=process.argv.slice(2); const b=fs.readFileSync(inp);
const r=stabilizeHead(b,{sourceSha256:createHash('sha256').update(b).digest('hex'),lowerY:+lo,upperY:+hi});
fs.writeFileSync(out,r.bytes); console.log('head weights: changed',r.changed,'core',r.core,'sha256',r.sha256);
