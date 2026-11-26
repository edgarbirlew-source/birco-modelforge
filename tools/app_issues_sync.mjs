// Copies new problem reports from the ModelForge app (Report a problem / screenshots in Edit with instructions) to GitHub,
// so builder threads can read them: pictures + report on the app-issues branch (reports/<id>/), and one GitHub issue
// per report (labels app-report, needs-cliff). Runs in .github/workflows/app-issues.yml. The app is reached with this
// workflow's GitHub Actions identity token (audience modelforge-issues), so no secret is stored anywhere.
// Usage: node tools/app_issues_sync.mjs <checkout of the app-issues branch>
import { mkdir, writeFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';

const APP = process.env.MF_APP_URL || 'https://modelforge-web-production.up.railway.app';
const REPO = process.env.GITHUB_REPOSITORY, GH = process.env.GITHUB_TOKEN, dir = process.argv[2];
if (!REPO || !GH || !dir) { console.error('needs GITHUB_REPOSITORY, GITHUB_TOKEN and a branch checkout folder'); process.exit(2); }

async function appToken() {
  const r = await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=modelforge-issues', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } });
  if (!r.ok) throw new Error('id token ' + r.status); return (await r.json()).value;
}
const gh = async (path, body) => { const r = await fetch('https://api.github.com/repos/' + REPO + path, { method: body ? 'POST' : 'GET', headers: { Authorization: 'Bearer ' + GH, Accept: 'application/vnd.github+json', 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); if (!r.ok) throw new Error(path + ' ' + r.status + ' ' + await r.text()); return r.json(); };
const git = (...a) => execFileSync('git', a, { cwd: dir, stdio: ['ignore', 'pipe', 'inherit'] }).toString();

const tok = await appToken(), auth = { Authorization: 'Bearer ' + tok };
const list = await fetch(APP + '/api/inbox/issues?unsynced=1', { headers: auth });
if (!list.ok) throw new Error('app ' + list.status);
const { issues } = await list.json();
console.log(issues.length + ' new report(s)');
for (const i of issues.slice().reverse()) {
  const rel = join('reports', i.id), out = join(dir, rel); await mkdir(out, { recursive: true });
  for (const im of i.images) {
    const r = await fetch(APP + '/api/inbox/issues/image?id=' + i.id + '&n=' + im.n, { headers: auth });
    if (!r.ok) throw new Error('image ' + i.id + '/' + im.n + ' ' + r.status);
    await writeFile(join(out, im.file), Buffer.from(await r.arrayBuffer()));
  }
  await writeFile(join(out, 'report.json'), JSON.stringify(i, null, 1));
  git('add', rel); git('commit', '-q', '-m', 'App report ' + i.id + ': ' + (i.note || 'screenshots').slice(0, 60));
  git('push', '-q', 'origin', 'HEAD:app-issues');
  const circled = [...new Set(i.images.flatMap(m => m.hits.map(h => h.name)))];
  const raw = f => `https://github.com/${REPO}/blob/app-issues/${rel}/${f}?raw=true`;
  const body = [
    `**Reported in the ModelForge app** on ${i.created} (report \`${i.id}\`).`, '',
    `> ${(i.note || '(no note, pictures only)').replace(/\n/g, '\n> ')}`, '',
    `- Model: **${i.model.title || i.model.id}** (\`${i.model.source}:${i.model.id}\`), ${i.model.version ? 'version ' + i.model.version : 'original'}${i.model.sha256 ? ', sha256 `' + i.model.sha256.slice(0, 12) + '`' : ''}`,
    `- Page: \`${i.page || '?'}\`${i.view ? ', view: ' + i.view : ''}${i.part ? ', selected part: ' + i.part : ''}`,
    circled.length ? `- Circled on a snapshot: ${circled.map(c => '`' + c + '`').join(', ')}` : '- Nothing circled on a snapshot of the model',
    i.from === 'edit' ? `- Sent with an Edit with instructions request${i.correctionId ? ' `' + i.correctionId + '`' : ''}` : '',
    ...(i.builder?.clauses?.length ? [' ', '**The app could not do this part, so it needs a builder:**', ...i.builder.clauses.map(c => `- “${c.text}”${c.parts?.length ? ' (about ' + c.parts.map(p => '`' + p + '`').join(', ') + ')' : ''}: ${c.reason}`), ' '] : []),
    `- Files: [reports/${i.id}](https://github.com/${REPO}/tree/app-issues/${rel}) (report.json has the camera of each snapshot and the 3D point of each circle)`, '',
    ...i.images.map(m => `**Picture ${m.n}** (${m.kind === 'snapshot' ? 'snapshot of the viewer' + (m.view ? ', ' + m.view : '') : 'added picture'}${m.hits.length ? ', circled ' + [...new Set(m.hits.map(h => h.name))].join(', ') : ''})\n\n![picture ${m.n}](${raw(m.file)})\n`),
    '', '_Filed automatically by the app-issues workflow. Close it when fixed, and mark the report Fixed in the app._',
  ].filter(x => x !== '').join('\n');
  const what = i.builder?.clauses?.[0]?.text || i.note || 'screenshots';
  const title = `App report${i.builder ? ' (needs a builder)' : ''}: ${i.model.title || i.model.id || 'ModelForge'}: ${what.split(/[.\n]/)[0].slice(0, 70)}`;
  const issue = await gh('/issues', { title, body, labels: ['app-report', 'needs-cliff'] });
  const ok = await fetch(APP + '/api/inbox/issues/synced', { method: 'POST', headers: { ...auth, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: i.id, number: issue.number, url: issue.html_url, path: rel }) });
  console.log(i.id, '->', '#' + issue.number, ok.ok ? 'marked in the app' : 'NOT marked in the app (' + ok.status + ')');
}
