/* Weights: see which bone moves each part of a rigged model (Edgar 2026-12-17, "All of them" to the five rig additions).
   - Pick a bone: the skin it moves turns red (all of it), yellow/green (part of it) or blue (none), like weight paint.
   - All bones: every bone gets its own colour, mixed where bones share the skin, so hard seams and stray patches show.
   - Tap a spot on the model: lists the bones that move that spot and how much, and picks the strongest one.
   - Bend test: turn the picked bone to see the elbow, armpit or neck fold before a move ever plays.
   - Problems: skin that no bone moves shows bright pink, and is counted.
   Read-only: nothing is saved, the model file never changes, and every colour and bend goes away with Done.
   Free: it all runs in the browser. */

/* Weight-paint colours (sRGB 0..1): blue = not moved, then cyan, green, yellow, red = moved fully by this bone */
const STOPS = [[0, [0.10, 0.16, 0.55]], [0.25, [0.0, 0.62, 0.9]], [0.5, [0.15, 0.8, 0.25]], [0.75, [0.98, 0.85, 0.1]], [1, [0.92, 0.12, 0.08]]];
export const UNWEIGHTED = [1, 0.1, 0.85];   // pink: no bone moves this point
export function heat(w) {
  const x = Math.min(1, Math.max(0, w));
  for (let i = 1; i < STOPS.length; i++) {
    const [b, cb] = STOPS[i]; if (x > b) continue;
    const [a, ca] = STOPS[i - 1], t = (x - a) / (b - a || 1);
    return ca.map((v, k) => v + (cb[k] - v) * t);
  }
  return STOPS[STOPS.length - 1][1].slice();
}
/* a clear, well-spread colour per bone (golden-angle hues), never the pink kept for unweighted skin */
export function boneColour(i) {
  const h = ((i * 137.508) % 360) / 360, s = 0.72, l = 0.52 - (i % 3) * 0.07;
  const f = n => { const k = (n + h * 12) % 12, a = s * Math.min(l, 1 - l); return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)); };
  let c = [f(0), f(8), f(4)];
  if (c[0] > 0.8 && c[2] > 0.6 && c[1] < 0.4) c = [c[0] * 0.6, c[1], c[2]];   // steer clear of pink
  return c;
}
/* skinIndex / skinWeight attributes -> per point: {bone index: weight}, with up to two sets (JOINTS_0/1 as three loads them) */
function sets(geometry) {
  const a = geometry.attributes, out = [];
  if (a.skinIndex && a.skinWeight) out.push([a.skinIndex, a.skinWeight]);
  if (a.skinIndex1 && a.skinWeight1) out.push([a.skinIndex1, a.skinWeight1]);
  return out;
}
const comp = (attr, i, k) => attr.getComponent ? attr.getComponent(i, k) : attr.array[i * attr.itemSize + k];
/* the bones (as skeleton indices) that move point i, strongest first, weights normalised to sum to 1 */
export function influences(geometry, i) {
  const m = new Map();
  for (const [si, sw] of sets(geometry)) for (let k = 0; k < si.itemSize; k++) {
    const w = comp(sw, i, k); if (!(w > 1e-4)) continue; const b = comp(si, i, k); m.set(b, (m.get(b) || 0) + w);
  }
  const sum = [...m.values()].reduce((s, w) => s + w, 0);
  return [...m.entries()].map(([bone, w]) => ({ bone, w: sum > 0 ? w / sum : 0 })).sort((a, b) => b.w - a.w);
}
/* how much bone b moves each point (0..1); NaN where no bone moves the point at all */
export function boneWeights(geometry, b) {
  const n = geometry.attributes.position.count, out = new Float32Array(n), S = sets(geometry);
  for (let i = 0; i < n; i++) {
    let mine = 0, sum = 0;
    for (const [si, sw] of S) for (let k = 0; k < si.itemSize; k++) { const w = comp(sw, i, k); if (!(w > 1e-4)) continue; sum += w; if (comp(si, i, k) === b) mine += w; }
    out[i] = sum > 1e-3 ? mine / sum : NaN;
  }
  return out;
}
/* counts for the Problems line: points no bone moves, points moved by more than 4 bones, bones that move nothing */
export function weightReport(geometry, boneCount) {
  const n = geometry.attributes.position.count, S = sets(geometry), used = new Uint8Array(boneCount);
  let unweighted = 0, over4 = 0;
  for (let i = 0; i < n; i++) {
    let sum = 0, cnt = 0;
    for (const [si, sw] of S) for (let k = 0; k < si.itemSize; k++) { const w = comp(sw, i, k); if (!(w > 1e-3)) continue; sum += w; cnt++; const b = comp(si, i, k); if (b < boneCount) used[b] = 1; }
    if (sum <= 1e-3) unweighted++; if (cnt > 4) over4++;
  }
  return { points: n, unweighted, over4, used };
}
/* sRGB -> linear, as three's renderer expects colours in the shader */
const lin = c => c.map(v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
/* per-point colours for one mesh: mode 'one' (weight of bone b) or 'all' (bone colours mixed by weight) */
export function colours(geometry, mode, b) {
  const n = geometry.attributes.position.count, out = new Float32Array(n * 3), pink = lin(UNWEIGHTED);
  if (!sets(geometry).length) return out;
  if (mode === 'one') {
    const w = boneWeights(geometry, b);
    for (let i = 0; i < n; i++) out.set(Number.isNaN(w[i]) ? pink : lin(heat(w[i])), i * 3);
    return out;
  }
  const cache = new Map(), col = j => { let c = cache.get(j); if (!c) cache.set(j, c = lin(boneColour(j))); return c; };
  for (let i = 0; i < n; i++) {
    const inf = influences(geometry, i);
    if (!inf.length) { out.set(pink, i * 3); continue; }
    let r = 0, g = 0, bl = 0; for (const { bone, w } of inf) { const c = col(bone); r += c[0] * w; g += c[1] * w; bl += c[2] * w; }
    out[i * 3] = r; out[i * 3 + 1] = g; out[i * 3 + 2] = bl;
  }
  return out;
}
/* a readable bone name: "mixamorig:LeftForeArm" -> "Left fore arm", "upperarm.L" -> "Upperarm (left)" */
export function niceBone(name) {
  let s = String(name || 'bone').replace(/^.*[:|]/, '');
  let side = '';
  const m = s.match(/^(.*?)[._\- ]([LR])$/) || s.match(/^(.*[a-z0-9])([LR])$/) || s.match(/^(.*?)[._\- ](left|right)$/i);
  if (m && m[1]) { side = /^l/i.test(m[2]) ? 'left' : 'right'; s = m[1]; }
  s = s.replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[._]+/g, ' ').trim();
  s = s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
  return side ? s + ' (' + side + ')' : s;
}

export function createWeights({ THREE, el, camera, canvas, controls, scene, stopAnims }) {
  let root = null, on = false, mode = 'one', pick = 0, bones = [], skinned = [], rigid = [], saved = new Map(), report = null, spot = null;
  let bend = { axis: 'x', deg: 0, bone: null, rest: null }, raf = 0, overlay = null, marker = null, showBones = true;
  const ray = new THREE.Raycaster(), v2 = new THREE.Vector2(), tmp = new THREE.Vector3();
  const mat = new THREE.MeshLambertMaterial({ color: 0xffffff, side: THREE.DoubleSide });
  mat.onBeforeCompile = sh => {
    sh.vertexShader = 'attribute vec3 mfC;\nvarying vec3 vMfC;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvMfC = mfC;');
    sh.fragmentShader = 'varying vec3 vMfC;\n' + sh.fragmentShader
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vMfC;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vMfC * 0.45;');
  };
  mat.customProgramCacheKey = () => 'mf-weights-1';
  const boneIndex = o => bones.indexOf(o);
  /* rigid pieces hung on a bone (glasses, a hat) move 100% with their nearest bone */
  const holder = o => { for (let p = o.parent; p; p = p.parent) if (p.isBone) return p; return null; };

  function paint() {
    if (!on) return;
    const b = bones[pick];
    for (const o of skinned) {
      const g = o.geometry, sk = o.skeleton.bones, local = sk.indexOf(b);
      let c;
      if (mode === 'one') c = colours(g, 'one', local < 0 ? -1 : local);
      else { // 'all': colour by the page-wide bone number, so the same bone has one colour on every mesh
        const n = g.attributes.position.count; c = new Float32Array(n * 3); const pink = lin(UNWEIGHTED);
        for (let i = 0; i < n; i++) {
          const inf = influences(g, i); if (!inf.length) { c.set(pink, i * 3); continue; }
          let r = 0, gg = 0, bl = 0; for (const { bone, w } of inf) { const col = lin(boneColour(Math.max(0, boneIndex(sk[bone])))); r += col[0] * w; gg += col[1] * w; bl += col[2] * w; }
          c[i * 3] = r; c[i * 3 + 1] = gg; c[i * 3 + 2] = bl;
        }
      }
      g.setAttribute('mfC', new THREE.BufferAttribute(c, 3));
    }
    for (const o of rigid) {
      const g = o.geometry, n = g.attributes.position.count, h = holder(o), c = new Float32Array(n * 3);
      const col = lin(mode === 'one' ? heat(h === b ? 1 : 0) : (h ? boneColour(Math.max(0, boneIndex(h))) : UNWEIGHTED));
      for (let i = 0; i < n; i++) c.set(col, i * 3);
      g.setAttribute('mfC', new THREE.BufferAttribute(c, 3));
    }
  }
  function swapIn() {
    for (const o of [...skinned, ...rigid]) { if (!saved.has(o)) saved.set(o, o.material); o.material = mat; }
  }
  function swapOut() {
    for (const [o, m] of saved) { if (o.material === mat) o.material = m; o.geometry?.deleteAttribute?.('mfC'); }
    saved.clear();
    root?.traverse(o => { if (o.geometry?.attributes?.mfC) o.geometry.deleteAttribute('mfC'); });   // and any copy another tool made meanwhile
  }
  /* bones drawn as thin lines over the model, the picked one thick and orange with a dot on its joint */
  function makeOverlay() {
    dropOverlay();
    const pos = new Float32Array(bones.length * 6), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    overlay = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.9, depthTest: false }));
    overlay.renderOrder = 998; overlay.frustumCulled = false; overlay.userData.mfHelper = true;
    const s = new THREE.Box3().setFromObject(root).getSize(tmp).length() || 1;
    marker = new THREE.Mesh(new THREE.SphereGeometry(s * 0.008, 12, 8), new THREE.MeshBasicMaterial({ color: 0xe8590c, depthTest: false }));
    marker.renderOrder = 999; marker.userData.mfHelper = true;
    const hl = new THREE.BufferGeometry(); hl.setAttribute('position', new THREE.BufferAttribute(new Float32Array(6 * 8), 3));
    marker.userData.line = new THREE.LineSegments(hl, new THREE.LineBasicMaterial({ color: 0xe8590c, depthTest: false, linewidth: 3 }));
    marker.userData.line.renderOrder = 999; marker.userData.line.frustumCulled = false;
    scene.add(overlay, marker, marker.userData.line);
  }
  function dropOverlay() {
    for (const o of [overlay, marker, marker?.userData.line]) if (o) { scene.remove(o); o.geometry.dispose(); o.material.dispose(); }
    overlay = marker = null;
  }
  const a = new THREE.Vector3(), c2 = new THREE.Vector3();
  function tick() {
    raf = requestAnimationFrame(tick);
    if (!on || !overlay) return;
    overlay.visible = marker.visible = marker.userData.line.visible = showBones;
    if (!showBones) return;
    const p = overlay.geometry.attributes.position; let k = 0;
    for (const b of bones) { if (!b.parent?.isBone) continue; b.parent.getWorldPosition(a); b.getWorldPosition(c2); p.setXYZ(k++, a.x, a.y, a.z); p.setXYZ(k++, c2.x, c2.y, c2.z); }
    for (; k < p.count; k++) p.setXYZ(k, 0, 0, 0);
    p.needsUpdate = true;
    const b = bones[pick]; if (!b) return;
    b.getWorldPosition(marker.position);
    const lp = marker.userData.line.geometry.attributes.position; let j = 0;
    const kids = b.children.filter(x => x.isBone).slice(0, 8);
    for (const ch of kids) { ch.getWorldPosition(c2); lp.setXYZ(j++, marker.position.x, marker.position.y, marker.position.z); lp.setXYZ(j++, c2.x, c2.y, c2.z); }
    for (; j < lp.count; j++) lp.setXYZ(j, marker.position.x, marker.position.y, marker.position.z);
    lp.needsUpdate = true;
  }

  /* Bend test: turn the picked bone about one of its own axes; Reset (or Done, or picking another bone) puts it back */
  function unbend() { if (bend.bone && bend.rest) bend.bone.quaternion.copy(bend.rest); bend.bone = null; bend.rest = null; bend.deg = 0; }
  function doBend(deg) {
    const b = bones[pick]; if (!b) return;
    if (bend.bone !== b) { unbend(); stopAnims?.(); bend.bone = b; bend.rest = b.quaternion.clone(); }
    bend.deg = deg;
    const ax = { x: new THREE.Vector3(1, 0, 0), y: new THREE.Vector3(0, 1, 0), z: new THREE.Vector3(0, 0, 1) }[bend.axis];
    b.quaternion.copy(bend.rest).multiply(new THREE.Quaternion().setFromAxisAngle(ax, deg * Math.PI / 180));
  }

  /* tap a spot: which bones move it */
  let downAt = null;
  const pd = ev => { if (on) downAt = { x: ev.clientX, y: ev.clientY, t: performance.now() }; };
  const pu = ev => {
    if (!on || !downAt) return; const d = Math.hypot(ev.clientX - downAt.x, ev.clientY - downAt.y), dt = performance.now() - downAt.t; downAt = null;
    if (d > 8 || dt > 600) return;
    const r = canvas.getBoundingClientRect(); v2.set((ev.clientX - r.left) / r.width * 2 - 1, -(ev.clientY - r.top) / r.height * 2 + 1);
    ray.setFromCamera(v2, camera);
    const hits = ray.intersectObjects([...skinned, ...rigid].filter(o => o.visible), false); const h = hits[0];
    if (!h) { spot = { none: true }; draw(); return; }
    const o = h.object;
    if (!o.isSkinnedMesh) { const b = holder(o); spot = { list: b ? [{ name: b.name, w: 1 }] : [], rigid: true }; if (b) setPick(boneIndex(b), false); draw(); return; }
    let best = -1, bd = Infinity;
    for (const vi of [h.face.a, h.face.b, h.face.c]) { o.getVertexPosition(vi, tmp); o.localToWorld(tmp); const dd = tmp.distanceToSquared(h.point); if (dd < bd) { bd = dd; best = vi; } }
    const inf = influences(o.geometry, best).filter(x => x.w >= 0.005).map(({ bone, w }) => ({ name: o.skeleton.bones[bone]?.name || '?', w, obj: o.skeleton.bones[bone] }));
    spot = { list: inf };
    if (inf[0]?.obj) setPick(boneIndex(inf[0].obj), false);
    draw();
  };
  canvas.addEventListener('pointerdown', pd, { capture: true });
  if (typeof window !== 'undefined') window.addEventListener('pointerup', pu);
  /* while weights are showing, a tap reads the spot instead of picking a part */
  canvas.addEventListener('click', ev => { if (on) { ev.stopImmediatePropagation(); ev.preventDefault(); } }, { capture: true });

  function setPick(i, clearSpot = true) {
    if (i < 0 || i >= bones.length) return;
    if (bones[i] !== bend.bone) unbend();
    pick = i; if (clearSpot) spot = null; paint(); draw();
  }
  function start() {
    if (!root || !bones.length) return;
    on = true; swapIn(); paint(); makeOverlay(); if (!raf) tick(); el.hidden = false; draw();
  }
  function stop() {
    unbend(); on = false; swapOut(); dropOverlay(); cancelAnimationFrame(raf); raf = 0; spot = null; draw();
  }

  const h = (tag, attrs = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) { if (k.startsWith('on')) e[k] = v; else if (v !== false && v != null) e.setAttribute(k, v === true ? '' : v); } e.append(...kids.filter(k => k != null)); return e; };
  function draw() {
    if (typeof document === 'undefined') return;
    el.textContent = '';
    if (!bones.length) { el.hidden = true; return; }
    if (!on) { el.hidden = true; return; }
    const pct = w => Math.round(w * 100) + '%';
    const head = h('div', { class: 'wt-row' }, h('strong', {}, '🦴 Weights'), h('span', { class: 'wt-sub' }, 'which bone moves each part · nothing is saved'),
      h('button', { type: 'button', class: 'tu-b wt-done', onclick: () => stop() }, 'Done'));
    const modes = h('div', { class: 'wt-row', role: 'group', 'aria-label': 'Show' },
      h('button', { type: 'button', class: 'tu-b' + (mode === 'one' ? ' on' : ''), 'aria-pressed': String(mode === 'one'), onclick: () => { mode = 'one'; paint(); draw(); } }, 'One bone'),
      h('button', { type: 'button', class: 'tu-b' + (mode === 'all' ? ' on' : ''), 'aria-pressed': String(mode === 'all'), onclick: () => { mode = 'all'; paint(); draw(); } }, 'All bones'),
      h('button', { type: 'button', class: 'tu-b' + (showBones ? ' on' : ''), 'aria-pressed': String(showBones), title: 'Draw the skeleton over the model', onclick: () => { showBones = !showBones; draw(); } }, 'Show bones'));
    const sel = h('select', { 'aria-label': 'Bone', class: 'wt-sel', onchange: e => setPick(+e.target.value) });
    bones.forEach((b, i) => { const o = new Option(niceBone(b.name) + (report && !report.used[i] ? ' · moves nothing' : ''), String(i)); o.title = b.name; sel.appendChild(o); });
    sel.value = String(pick);
    const pickRow = h('div', { class: 'wt-row' },
      h('button', { type: 'button', class: 'tu-b', 'aria-label': 'Previous bone', onclick: () => setPick((pick - 1 + bones.length) % bones.length) }, '◀'),
      sel,
      h('button', { type: 'button', class: 'tu-b', 'aria-label': 'Next bone', onclick: () => setPick((pick + 1) % bones.length) }, '▶'));
    const key = mode === 'one'
      ? h('div', { class: 'wt-key' }, h('span', { class: 'wt-bar' }), h('span', {}, 'blue = not moved'), h('span', {}, 'red = moved fully'), h('span', {}, h('i', { class: 'wt-sw', style: 'background:rgb(255,26,217)' }), ' pink = no bone'))
      : h('div', { class: 'wt-key' }, h('span', {}, 'Each bone has its own colour; mixed colours are skin shared by two bones. A sharp line between colours is a hard seam that will crease when it bends.'));
    let spotEl = h('p', { class: 'wt-sub' }, 'Tap the model to see which bones move that spot.');
    if (spot?.none) spotEl = h('p', { class: 'wt-sub' }, 'No skin there. Tap on the model.');
    else if (spot?.list) spotEl = h('p', { class: 'wt-spot' }, spot.list.length
      ? 'This spot moves with: ' + spot.list.map(x => niceBone(x.name) + ' ' + pct(x.w)).join(', ') + (spot.rigid ? ' (a separate piece on that bone)' : '')
      : 'No bone moves this spot.');
    const bendRow = h('div', { class: 'wt-row' }, h('span', { class: 'wt-sub' }, 'Bend test:'),
      ...[['x', 'Bend'], ['z', 'Side'], ['y', 'Twist']].map(([ax, label]) => h('button', { type: 'button', class: 'tu-b' + (bend.axis === ax ? ' on' : ''), 'aria-pressed': String(bend.axis === ax), onclick: () => { const d = bend.deg; unbend(); bend.axis = ax; if (d) doBend(d); draw(); } }, label)));
    const slider = h('input', { type: 'range', min: '-120', max: '120', step: '1', value: String(bend.bone === bones[pick] ? bend.deg : 0), 'aria-label': 'Bend the picked bone (degrees)', class: 'wt-range' });
    const deg = h('span', { class: 'wt-deg' }, (bend.bone === bones[pick] ? bend.deg : 0) + '°');
    slider.oninput = () => { doBend(+slider.value); deg.textContent = slider.value + '°'; };
    const bend2 = h('div', { class: 'wt-row' }, slider, deg, h('button', { type: 'button', class: 'tu-b', onclick: () => { unbend(); draw(); } }, 'Reset'));
    let probs = null;
    if (report) {
      const L = [];
      if (report.unweighted) L.push(report.unweighted.toLocaleString() + ' points no bone moves (pink): they will stay behind when the model moves');
      if (report.over4) L.push(report.over4.toLocaleString() + ' points moved by more than 4 bones (games keep only 4)');
      probs = h('p', { class: 'wt-sub' + (L.length ? ' wt-warn' : '') }, L.length ? '⚠ ' + L.join('; ') + '.' : '✓ Every point is moved by at least one bone.');
    }
    el.append(head, modes, pickRow, key, spotEl, bendRow, bend2, probs, h('p', { class: 'wt-sub' }, 'Tip: play a move (Moves) with the colours on to see where the skin stretches.'));
    el.hidden = false;
  }

  function attach(r) {
    if (on) stop();
    root = r; bones = []; skinned = []; rigid = []; report = null; spot = null; pick = 0;
    const seen = new Set();
    r?.traverse(o => { if (o.isSkinnedMesh && !o.userData.mfOverlay && !o.userData.mfHelper) { skinned.push(o); for (const b of o.skeleton.bones) if (!seen.has(b)) { seen.add(b); bones.push(b); } } });
    if (skinned.length) r.traverse(o => { if (o.isMesh && !o.isSkinnedMesh && !o.userData.mfHelper && !o.userData.mfOverlay && o.geometry?.attributes?.position && holder(o)) rigid.push(o); });
    if (bones.length) {
      let un = 0, o4 = 0; const used = new Uint8Array(bones.length);
      for (const o of skinned) { const rep = weightReport(o.geometry, o.skeleton.bones.length); un += rep.unweighted; o4 += rep.over4; o.skeleton.bones.forEach((b, i) => { if (rep.used[i]) used[boneIndex(b)] = 1; }); }
      for (const o of rigid) { const b = holder(o); if (b && boneIndex(b) >= 0) used[boneIndex(b)] = 1; }
      report = { unweighted: un, over4: o4, used };
      /* start on a bone people check first: the left forearm or elbow, else the first bone that moves skin */
      const want = bones.findIndex(b => /fore ?arm.*(l|left)\b|(left|l).*fore ?arm|lower ?arm.*\.?l$/i.test(niceBone(b.name)) || /forearm[._]?l$|leftforearm/i.test(b.name));
      pick = want >= 0 ? want : Math.max(0, report.used.indexOf(1));
    }
    draw();
    return bones.length > 0;
  }
  function detach() { if (on) stop(); root = null; bones = []; skinned = []; rigid = []; draw(); }
  return {
    attach, detach, start, stop,
    get on() { return on; }, get available() { return bones.length > 0; }, get bones() { return bones; }, get pick() { return pick; },
    setPick, setMode: m => { mode = m; paint(); draw(); }, bendTo: (deg, axis) => { if (axis) bend.axis = axis; doBend(deg); }, unbend, get report() { return report; },
  };
}
