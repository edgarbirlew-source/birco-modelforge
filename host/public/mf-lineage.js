/* Workbench > Model > Source & history (docs/CHARACTER_LINEAGE.md).
   One linked record per character (/models/characters.json, with sha256, facts and changes added by GET /api/characters): the source art, how it was built (route, job, settings,
   prompt, cost) and every version in order, each with what it changed (mesh, textures, skeleton, weights, moves, face).
   Any version traces back to the art it came from. Builds made in the app (Make a 3D model, Uploads) show their own
   inputs and settings from the build record. Read only: nothing here changes a model. */
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const PART_NAMES = { mesh: 'mesh', textures: 'textures', skeleton: 'skeleton', weights: 'skin weights', moves: 'moves', face: 'face rig' };
const STATUS = { library: 'In the library', preview: 'Preview (not passed review)', archived: 'Archived (kept for rollback)' };
const drive = id => 'https://drive.google.com/file/d/' + encodeURIComponent(id) + '/view';
const n = x => Number(x || 0).toLocaleString('en-US');

let DATA = null, JOBS = null;
async function data() {
  if (DATA) return DATA;
  try { const r = await fetch('/api/characters', { cache: 'no-cache' }); DATA = r.ok ? await r.json() : { characters: [] }; }
  catch { DATA = { characters: [] }; }
  return DATA;
}
async function jobs() {   /* signed-in owner only; without it the build section just shows the recorded settings */
  if (JOBS) return JOBS;
  try { const r = await fetch('/api/gen/jobs', { cache: 'no-cache' }); JOBS = r.ok ? ((await r.json()).jobs || []) : []; }
  catch { JOBS = []; }
  return JOBS;
}

/* Where a library model sits: { character, line, index } or null. */
export function findVersion(doc, libId) {
  for (const c of doc?.characters || []) for (const line of c.lines || []) {
    const i = (line.versions || []).findIndex(v => v.lib === libId);
    if (i >= 0) return { character: c, line, index: i };
  }
  return null;
}

function factsLine(f) {
  if (!f) return '';
  const bits = [n(f.triangles) + ' triangles', f.textures + (f.textures === 1 ? ' texture' : ' textures') + (f.texture_max_px ? ' (up to ' + f.texture_max_px + ' px)' : '')];
  bits.push(f.bones ? f.bones + ' bones' : 'no rig');
  if (f.clips?.length) bits.push(f.clips.length + (f.clips.length === 1 ? ' move' : ' moves'));
  if (f.face_shapes?.length) bits.push(f.face_shapes.length + ' face shapes');
  if (f.eye_nodes?.some(x => /eyeball/i.test(x))) bits.push('real eyeballs');
  else if (f.eye_nodes?.length) bits.push('eye anchors');
  return bits.join(' · ');
}
function changedLine(v, first) {
  if (!v.lib) return '';
  if (!v.changed) return first ? 'First version from the source' : 'Made from the step above';
  if (!v.changed.length) return 'Same file contents as the version before';
  return 'Changed: ' + v.changed.map(p => PART_NAMES[p] || p).join(', ');
}
function artHtml(a) {
  const pic = a.thumb ? `<img class="lin-thumb" src="/models/${esc(a.thumb)}" alt="${esc(a.title)}" loading="lazy">` : '';
  const links = [];
  if (a.thumb) links.push(`<a href="/models/${esc(a.thumb)}" target="_blank" rel="noopener">Picture</a>`);
  if (a.drive_id) links.push(`<a href="${drive(a.drive_id)}" target="_blank" rel="noopener">Full-size sheet on Drive</a>`);
  if (a.repo_path) links.push(`<span class="mono">${esc(a.repo_path)}</span>`);
  const sha = a.sha256 ? `<div class="lin-sub mono" title="sha256 of the sheet file">${esc(a.file || '')} · ${esc(a.sha256.slice(0, 12))}</div>` : '';
  const warn = a.missing ? '<div class="lin-warn">Not linked yet: the file is not stored in ModelForge.</div>' : a.private && !a.note ? '<div class="lin-sub">Private: never stored in GitHub or shown here.</div>' : '';
  return `<div class="lin-art">${pic}<div><strong>${esc(a.title)}</strong>${sha}${warn}${a.note ? `<div class="lin-sub">${esc(a.note)}</div>` : ''}${links.length ? `<div class="lin-links">${links.join(' · ')}</div>` : ''}</div></div>`;
}
function settingsHtml(s) {
  if (!s || typeof s !== 'object') return '';
  return Object.entries(s).map(([k, v]) => `<span class="lin-chip">${esc(k)}: ${esc(v)}</span>`).join('');
}
function buildHtml(b, job) {
  if (!b && !job) return '';
  const rows = [];
  if (b?.route) rows.push(`<div>${esc(b.route)}</div>`);
  if (b?.job) rows.push(`<div class="lin-sub">Build job <span class="mono">${esc(b.job)}</span></div>`);
  const set = settingsHtml(b?.settings) + (job?.recipe ? settingsHtml({ recipe: job.recipe.version, views: job.recipe.referenceCount }) : '');
  if (set) rows.push(`<div class="lin-chips">${set}</div>`);
  if (b?.views) rows.push(`<div class="lin-sub">Views: ${esc(b.views)}</div>`);
  const prompt = job ? job.prompt : b?.prompt;
  rows.push(`<div class="lin-sub">Prompt: ${prompt ? '“' + esc(prompt) + '”' : job ? 'none (pictures only)' : 'not recorded'}</div>`);
  const cost = job ? (job.cost ?? job.est) : b?.cost_usd;
  if (cost != null) rows.push(`<div class="lin-sub">Cost: ${Number(cost) ? 'about $' + Number(cost).toFixed(2) : 'free (no paid tools)'}</div>`);
  if (job?.images?.length) rows.push(`<div class="lin-inputs">${job.images.slice(0, 12).map((u, i) => /^\/api\/gen\/file\?/.test(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener"><img src="${esc(u)}" alt="Input picture ${i + 1}" loading="lazy"></a>` : '').join('')}</div><div class="lin-sub">The exact pictures this build was given (from the build record).</div>`);
  if (b?.note) rows.push(`<div class="lin-sub">${esc(b.note)}</div>`);
  return `<div class="lin-build">${rows.join('')}</div>`;
}
function versionHtml(v, i, current, open) {
  const here = v.lib && v.lib === current;
  const title = v.lib ? (v.title || v.lib) : v.title;
  const st = v.lib ? `<span class="lin-tag lin-${esc(v.status)}">${esc(STATUS[v.status] || v.status)}</span>` : '<span class="lin-tag">Step outside the library</span>';
  const open1 = v.lib && !here && v.status !== 'archived' ? `<button type="button" class="lin-open" data-lib="${esc(v.lib)}">Open</button>` : '';
  const arch = v.status === 'archived' ? `<a href="/models/?view=archive" target="_blank" rel="noopener">Archive</a>` : '';
  const sha = v.sha256 ? `<span class="mono" title="sha256 of this exact file">${esc(v.sha256.slice(0, 12))}</span>` : v.sha256_prefix ? `<span class="mono">${esc(v.sha256_prefix)}…</span>` : '';
  const where = v.where ? `<div class="lin-sub">Where: ${esc(v.where)}${v.drive_id ? ` · <a href="${drive(v.drive_id)}" target="_blank" rel="noopener">Drive</a>` : ''}</div>` : '';
  const fp = v.facts?.fingerprints ? `<div class="lin-sub mono" title="Fingerprints: the same bytes give the same value">${Object.entries(v.facts.fingerprints).filter(([, x]) => x).map(([k, x]) => esc(PART_NAMES[k] || k) + ' ' + esc(x.slice(0, 8))).join(' · ')}</div>` : '';
  return `<li class="lin-v${here ? ' lin-here' : ''}"><div class="lin-vh"><strong>${here ? '▶ ' : ''}${esc(title)}</strong> ${st}</div>
    <div class="lin-sub">${[v.date, sha, v.lib ? `<span class="mono">${esc(v.lib)}</span>` : ''].filter(Boolean).join(' · ')}</div>
    ${v.lib ? `<div class="lin-ch">${esc(changedLine(v, i === 0))}</div>` : ''}
    ${v.facts ? `<div class="lin-sub">${esc(factsLine(v.facts))}</div>` : ''}${where}
    ${v.made_by ? `<div class="lin-sub">Made by ${esc(v.made_by)}</div>` : ''}${v.review ? `<div class="lin-sub">Review: ${esc(v.review)}</div>` : ''}
    ${v.why ? `<div class="lin-sub">Archived: ${esc(v.why)}</div>` : ''}${v.note ? `<div class="lin-sub">${esc(v.note)}</div>` : ''}
    ${open ? fp : ''}<div class="lin-links">${open1}${arch}</div></li>`;
}

export function characterHtml(doc, libId) {
  const at = findVersion(doc, libId);
  if (!at) return null;
  const { character: c, line } = at;
  const art = (c.source_art || []).find(a => a.id === line.source_art) || (c.source_art || [])[0];
  const others = (c.lines || []).filter(l => l !== line);
  return `<div class="lin-head"><strong>${esc(c.name)}</strong> <span class="lin-sub">${esc(c.project || '')}${c.height_m ? ' · ' + esc(c.height_m) + ' m on the sheet' : ''}</span></div>
  <h4>1. Source art</h4>${art ? artHtml(art) : '<div class="lin-warn">No source art recorded.</div>'}
  <h4>2. How it was built</h4><div class="lin-sub">${esc(line.title)}</div><div data-lin-build>${buildHtml(line.build, null)}</div>
  <h4>3. Versions, oldest first</h4><ol class="lin-list">${line.versions.map((v, i) => versionHtml(v, i, libId, v.lib === libId)).join('')}</ol>
  ${others.length ? `<h4>Other builds of ${esc(c.name)}</h4><ul class="lin-list">${others.map(l => {
    const last = [...l.versions].reverse().find(v => v.lib && v.status !== 'archived');
    return `<li class="lin-v"><div>${esc(l.title)}</div>${last ? `<div class="lin-links"><button type="button" class="lin-open" data-lib="${esc(last.lib)}">Open ${esc(last.lib)}</button></div>` : ''}</li>`;
  }).join('')}</ul>` : ''}`;
}

const CSS = `.lineage{border:1px solid var(--line);border-radius:6px;padding:10px;display:grid;gap:6px;background:var(--panel)}
.lineage h4{margin:8px 0 2px;font-size:.9rem}.lin-sub{font-size:.82rem;color:var(--muted)}.lin-warn{font-size:.85rem;color:#b54708}
.lin-art{display:flex;gap:10px;align-items:flex-start}.lin-thumb{width:96px;border-radius:6px;border:1px solid var(--line)}
.lin-links{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:.85rem;margin-top:2px}.lin-chips{display:flex;flex-wrap:wrap;gap:4px}
.lin-chip,.lin-tag{font-size:.75rem;border:1px solid var(--line);border-radius:10px;padding:1px 7px}.lin-library{border-color:#2f9e44}.lin-preview{border-color:#e8590c}.lin-archived{opacity:.75}
.lin-list{margin:0;padding-left:20px;display:grid;gap:8px}.lin-v{padding:4px 0}.lin-here{background:rgba(232,89,12,.08);border-radius:6px;padding:4px 6px}
.lin-ch{font-size:.85rem}.lin-open{min-height:36px;border-radius:6px;padding:4px 10px}.lin-inputs{display:flex;flex-wrap:wrap;gap:4px}.lin-inputs img{height:72px;border-radius:4px;border:1px solid var(--line)}`;

/* button: the menu button (greyed out, never hidden, when the model has no record); panel: the div under the view;
   open(libId): opens a library model in the Workbench; reveal(el): scrolls the panel into sight. */
export function mountLineage({ button, panel, open, reveal }) {
  if (!document.getElementById('mf-lineage-css')) { const s = document.createElement('style'); s.id = 'mf-lineage-css'; s.textContent = CSS; document.head.appendChild(s); }
  let cur = { lib: null, job: null }, seq = 0;
  const NONE = 'Source & history: this model has no source record yet (characters made from art get one)';
  button.onclick = () => { if (button.disabled) return; panel.hidden = !panel.hidden; button.classList.toggle('on', !panel.hidden); if (!panel.hidden) { render(); reveal?.(panel); } };
  panel.addEventListener('click', e => { const b = e.target.closest('.lin-open'); if (b) open?.(b.dataset.lib); });
  async function render() {
    const my = ++seq, doc = await data();
    if (my !== seq) return;
    const html = cur.lib ? characterHtml(doc, cur.lib) : null;
    if (html) {
      panel.innerHTML = '<div class="lin-sub">Source &amp; history: read only, nothing here changes the model.</div>' + html;
      const at = findVersion(doc, cur.lib), j = at?.line?.build?.job;
      if (j) { const list = await jobs(); if (my !== seq) return; const job = list.find(x => x.id === j);
        if (job) panel.querySelector('[data-lin-build]').innerHTML = buildHtml(at.line.build, job); }
      return;
    }
    if (cur.job) {
      const list = await jobs(); if (my !== seq) return;
      const job = list.find(x => x.id === cur.job);
      panel.innerHTML = '<div class="lin-sub">Source &amp; history: read only.</div><h4>Built in ModelForge</h4>' +
        (job ? `<div><strong>${esc(job.name || job.id)}</strong></div>` + buildHtml({ route: job.route === 'gpu' || job.engine ? (job.engine || 'Uploads screen GPU build') : 'Models > Make a 3D model (Rodin Gen-2)', job: job.id, note: job.instruction ? 'Your words: “' + job.instruction + '”' : null }, job)
          : '<div class="lin-sub">This build\'s record is not available (sign in, or it was removed).</div>') +
        '<div class="lin-sub">Not linked to a character record yet. Add it to /models/characters.json to trace its later versions.</div>';
      return;
    }
    panel.innerHTML = '<div class="lin-sub">' + esc(NONE) + '</div>';
  }
  return {
    async set(libId, jobId) {
      cur = { lib: libId || null, job: jobId || null };
      const doc = await data();
      const has = !!(cur.lib && findVersion(doc, cur.lib)) || !!cur.job;
      button.disabled = !has;
      button.title = has ? 'Source & history: the art this model was made from, how it was built, and every version in order' : NONE;
      if (!has) { panel.hidden = true; button.classList.remove('on'); }
      else if (!panel.hidden) render();
    },
  };
}
