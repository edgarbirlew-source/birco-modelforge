/* Take the rig off a rigged GLB: skin, joint nodes and body clips go; the points stay where they are at rest. Each
   point's share of the jaw bone becomes the _JAW attribute (recon/creatures_v2/mouth.py's format), so Rig it gives the
   re-rigged animal the same mouth. Morph targets, morph ('weights') clips and the face extras (faceRig) are kept. */
import { readGLB, writeGLB } from './edit-engine.mjs';
import { accessorF, adder, prune } from './rig.mjs';
export async function stripRig(bytes) {
  const doc = await readGLB(Buffer.from(bytes)), { json } = doc, acc = adder(doc), skin = json.skins?.[0];
  if (!skin) return { bytes: Buffer.from(bytes), info: { stripped: false } };
  const jn = new Set(skin.joints), jawJ = skin.joints.findIndex(j => json.nodes[j].name === 'jaw');
  const parent = new Array(json.nodes.length).fill(-1); json.nodes.forEach((n, i) => (n.children || []).forEach(c => parent[c] = i));
  // rig_root: the common parent of the joints (or the skeleton node)
  const drop = new Set(jn); if (skin.skeleton != null && !json.nodes[skin.skeleton].mesh) drop.add(skin.skeleton);
  for (const j of jn) { let p = parent[j]; while (p >= 0 && !json.nodes[p].mesh && json.nodes[p].name === 'rig_root') { drop.add(p); p = parent[p]; } }
  let jawPts = 0;
  // a rig whose jaw came from the creature kit has no mouth note: keep its hinge so the jaw still opens after re-rigging
  if (jawJ >= 0 && !json.extras?.mouth && skin.inverseBindMatrices != null) { const m = accessorF(doc, skin.inverseBindMatrices), o = jawJ * 16; json.extras = { ...(json.extras || {}), mouth: { hinge: [-m[o + 12], -m[o + 13], -m[o + 14]], gape_deg: 26, from: 'kit jaw joint' } }; }
  for (const n of json.nodes) {
    if (n.skin == null || n.mesh == null) continue;
    for (const p of json.meshes[n.mesh].primitives) {
      const a = p.attributes; if (a.JOINTS_0 == null) continue;
      if (jawJ >= 0) { const J = accessorF(doc, a.JOINTS_0), W = accessorF(doc, a.WEIGHTS_0), jw = new Float32Array(J.length / 4);
        for (let i = 0; i < jw.length; i++) for (let k = 0; k < 4; k++) if (J[i * 4 + k] === jawJ) jw[i] += W[i * 4 + k];
        if (jw.some(x => x > .01)) { a._JAW = acc(jw, 'SCALAR'); jawPts += jw.filter(x => x > .5).length; } }
      delete a.JOINTS_0; delete a.WEIGHTS_0;
    }
    delete n.skin;
  }
  // keep only animation channels that drive morph weights (face clips); body clips go
  json.animations = (json.animations || []).map(a => ({ ...a, channels: a.channels.filter(c => c.target.path === 'weights' && !drop.has(c.target.node)) })).filter(a => a.channels.length);
  json.animations.forEach(a => { const used = [...new Set(a.channels.map(c => c.sampler))], m = new Map(used.map((s, i) => [s, i])); a.samplers = used.map(s => a.samplers[s]); a.channels.forEach(c => c.sampler = m.get(c.sampler)); });
  if (!json.animations.length) delete json.animations;
  delete json.skins;
  // remove dropped nodes and renumber
  const keep = json.nodes.map((_, i) => !drop.has(i)), map = new Map(); let k = 0; json.nodes.forEach((_, i) => { if (keep[i]) map.set(i, k++); });
  json.nodes = json.nodes.filter((_, i) => keep[i]); for (const n of json.nodes) if (n.children) { n.children = n.children.filter(c => map.has(c)).map(c => map.get(c)); if (!n.children.length) delete n.children; }
  for (const s of json.scenes) s.nodes = s.nodes.filter(c => map.has(c)).map(c => map.get(c));
  for (const a of json.animations || []) for (const c of a.channels) c.target.node = map.get(c.target.node);
  const sc = json.scenes[json.scene || 0]; const oldRig = sc.extras?.rig; if (sc.extras) { delete sc.extras.rig; }
  prune(json);
  doc.parts = []; // nothing re-written by writeGLB's edit path
  return { bytes: writeGLB(doc), info: { stripped: true, joints: jn.size, jawPoints: jawPts, oldRig: oldRig ? { type: oldRig.type, clips: oldRig.clips } : null } };
}
