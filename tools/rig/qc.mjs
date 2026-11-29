import { readFileSync } from 'node:fs';
import { rigQC, qcSummary } from '/home/claude/birco-modelforge/host/rig-qc.mjs';
const [f, only] = process.argv.slice(2);
const t0 = Date.now(); const q = await rigQC(readFileSync(f), { samples: 10, clips: only ? only.split(',') : null });
console.log(f.split('/').pop(), 'H', q.H, 'verts', q.verts, 'seams', q.seams, (Date.now() - t0) / 1000 + 's');
for (const c of qcSummary(q)) console.log(' ', c.pass ? 'ok  ' : 'FAIL', c.name.padEnd(9), 'cr', String(c.creases).padStart(4), JSON.stringify(c.creaseAt).slice(0, 70).padEnd(70), 'col', c.collapsed, 'str', c.stretched, 'tear', c.tear, 'under', c.under, 'loop', c.loop, c.footSlide ? 'foot ' + c.footSlide.worst + ' v' + c.footSlide.speed : '');
