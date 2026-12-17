// Character source records (docs/CHARACTER_LINEAGE.md). The code lives in host/lineage.mjs (the server serves it).
//   node tools/characters/lineage.mjs --check        CI: every record resolves (library ids, files, sha256, thumbnails, repo paths)
//   node tools/characters/lineage.mjs --print [id]   the computed record(s), as GET /api/characters returns them
//   node tools/characters/lineage.mjs --facts A.glb  facts and part fingerprints of any GLB
import { readFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { FILE, build, uncovered, glbFacts, sha256 } from '../../host/lineage.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const [mode, arg] = process.argv.slice(2);
if (mode === '--facts') {
  for (const f of process.argv.slice(3)) { const b = readFileSync(f); console.log(JSON.stringify({ file: f, sha256: sha256(b), ...glbFacts(b) }, null, 1)); }
  process.exit(0);
}
if (!['--check', '--print'].includes(mode)) { console.error('usage: lineage.mjs --check | --print [id] | --facts A.glb'); process.exit(2); }
const src = JSON.parse(readFileSync(FILE, 'utf8'));
const { doc, errors } = build(src);
for (const c of src.characters) for (const a of c.source_art || [])
  if (a.repo_path && !existsSync(join(ROOT, a.repo_path))) errors.push(`${c.id}: ${a.repo_path} is missing`);
const computed = src.characters.flatMap(c => (c.lines || []).flatMap(l => l.versions.filter(v => v.sha256 || v.facts || v.changed).map(v => `${c.id}/${v.lib}`)));
if (computed.length) errors.push(`characters.json holds computed fields (sha256, facts, changed) for ${computed.join(', ')}: these are worked out from the files, leave them out`);
if (mode === '--print') {
  console.log(JSON.stringify(arg ? doc.characters.find(c => c.id === arg) : doc, null, 1));
} else {
  const miss = uncovered(doc);
  if (miss.length) console.log(`note: ${miss.length} library character(s) have no source record yet: ${miss.join(', ')}`);
  const versions = doc.characters.reduce((a, c) => a + c.lines.reduce((b, l) => b + l.versions.filter(v => v.lib).length, 0), 0);
  for (const e of errors) console.error('FAIL ' + e);
  if (!errors.length) console.log(`characters.json OK: ${doc.characters.length} characters, ${versions} library versions, every link resolves`);
}
process.exit(errors.length ? 1 : 0);
