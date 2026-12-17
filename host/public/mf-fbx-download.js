/* Download FBX (Edgar 2026-12-17): turns the model's GLB into an FBX in this page and saves it.
 * Nothing is uploaded; the conversion is host/public/mf-fbx.mjs (plain JavaScript, no Blender).
 * Bones, skin weights, face shapes (blend shapes), textures and every animation clip go into the file,
 * for Blender, Maya and Unreal. WebP textures are turned into PNG first because Unreal and Maya cannot read WebP.
 *
 *   import { downloadFbx } from '/mf-fbx-download.js';
 *   await downloadFbx(glbUrl, 'name', msg => status.textContent = msg);
 */
import { glbToFbx } from '/mf-fbx.mjs?v=20261217b';

let decoder = null;
async function meshopt() {
  if (!decoder) decoder = (await import('/vendor/three/addons/libs/meshopt_decoder.module.js')).MeshoptDecoder;
  await decoder.ready; return decoder;
}

async function toPng(bytes, mimeType) {
  const bmp = await createImageBitmap(new Blob([bytes], { type: mimeType }));
  const c = typeof OffscreenCanvas === 'function' ? new OffscreenCanvas(bmp.width, bmp.height) : Object.assign(document.createElement('canvas'), { width: bmp.width, height: bmp.height });
  c.getContext('2d').drawImage(bmp, 0, 0);
  const blob = c.convertToBlob ? await c.convertToBlob({ type: 'image/png' }) : await new Promise(r => c.toBlob(r, 'image/png'));
  return { bytes: new Uint8Array(await blob.arrayBuffer()), mimeType: 'image/png', ext: 'png' };
}

export const fbxName = s => String(s || 'model').replace(/\.(glb|gltf)$/i, '').replace(/ \((private upload|this device only)\)$/, '').replace(/[^\w.-]+/g, '_').replace(/^_+|_+$/g, '').slice(0, 80) || 'model';

/* What the file holds, in plain words. */
export function describe(report) {
  const p = [];
  if (report.bones) p.push(`${report.bones} bones`);
  if (report.skinnedMeshes) p.push(`skin weights on ${report.skinnedMeshes} part${report.skinnedMeshes > 1 ? 's' : ''}`);
  if (report.shapes.length) p.push(`${new Set(report.shapes).size} face shapes`);
  if (report.textures) p.push(`${report.textures} texture${report.textures > 1 ? 's' : ''}`);
  if (report.clips.length) p.push(`${report.clips.length} clip${report.clips.length > 1 ? 's' : ''} (${report.clips.slice(0, 6).join(', ')}${report.clips.length > 6 ? '…' : ''})`);
  return p.length ? p.join(', ') : 'mesh and materials only (no rig in this model)';
}

export async function downloadFbx(src, name, say = () => {}) {
  say('Making the FBX…');
  const base = typeof src === 'string' ? new URL(src, location.href) : null;
  const glb = typeof src === 'string' ? await fetch(base, { credentials: 'same-origin', cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error('Could not read the model (HTTP ' + r.status + ')'); return r.arrayBuffer(); }) : src;
  const { bytes, report } = await glbToFbx(glb, {
    title: name,
    meshopt: await meshopt(),
    transcodeImage: (b, type) => type === 'image/webp' ? toPng(b, type) : null,
    loadUri: async uri => { const r = await fetch(new URL(uri, base || location.href), { credentials: 'same-origin' }); if (!r.ok) throw new Error('Could not read ' + uri); return r.arrayBuffer(); },
  });
  const file = fbxName(name) + '.fbx';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([bytes], { type: 'application/octet-stream' }));
  a.download = file; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
  const mb = (bytes.byteLength / 1048576).toFixed(1);
  say(`Saved ${file} (${mb} MB): ${describe(report)}.${report.warnings.length ? ' Note: ' + report.warnings.join(' ') : ''}`);
  return report;
}
