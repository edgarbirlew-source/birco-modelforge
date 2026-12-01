// A more real look for photo-painted characters, in the Workbench (Edgar 2026-11-30: "more hyperrealism").
// Photo-painted models use unlit materials so their own photo colours show exactly; that also makes them look flat, painted
// and pasted onto the floor. Turning them into lit materials washed Cohen out to clay grey (#596), so the photo colours stay
// and two light touches are added on top:
//  1) relight: a soft key light from the upper left of the viewer shapes the form (cheeks, folds, limbs turn away into soft
//     shade, about -15% to +8%, with a slightly warm skin-like edge where light turns to shade). Colours on average unchanged.
//  2) contactShadow: a soft shadow on the floor under the feet that follows the body, so he stands on the ground.
const done = new WeakSet();
export function relight(THREE, root, strength = 1) {
  const S = { strength, on: true, mats: new Set() };
  const patch = m => {
    if (!m || done.has(m) || !(m.isMeshBasicMaterial) || (m.transparent && !m.depthWrite)) return;
    done.add(m); S.mats.add(m);
    m.onBeforeCompile = sh => {
      sh.uniforms.mfK = { get value() { return S.on ? 0.15 * S.strength : 0; } };
      sh.vertexShader = sh.vertexShader.replace('void main() {', 'varying vec3 vMfN;\nvoid main() {')
        .replace('#include <begin_vertex>', '#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )\n vMfN = transformedNormal;\n#else\n vMfN = normalMatrix * vec3( normal );\n#endif\n#include <begin_vertex>');
      sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'varying vec3 vMfN;\nuniform float mfK;\nvoid main() {')
        .replace('#include <opaque_fragment>', `{ vec3 n = normalize( vMfN ) * ( gl_FrontFacing ? 1.0 : -1.0 );
  float w = clamp( ( dot( n, normalize( vec3( -0.45, 0.6, 0.66 ) ) ) + 0.35 ) / 1.35, 0.0, 1.0 );
  float sh = mix( 1.0 - mfK, 1.0 + mfK * 0.55, w * w * ( 3.0 - 2.0 * w ) );
  float edge = w * ( 1.0 - w ) * 4.0;
  outgoingLight *= sh * mix( vec3( 1.0 ), vec3( 1.035, 0.99, 0.975 ), edge * mfK * 4.0 ); }
#include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'mfRelit';
    m.needsUpdate = true;
  };
  S.scan = () => root.traverse(o => { if (o.isMesh) (Array.isArray(o.material) ? o.material : [o.material]).forEach(patch); });
  S.scan();
  return S;
}
export function contactShadow(THREE, root, scene) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(0,0,0,0.55)'); gr.addColorStop(0.45, 'rgba(0,0,0,0.3)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -1 }));
  mesh.rotation.x = -Math.PI / 2; mesh.renderOrder = 1; mesh.name = 'mf_contact_shadow'; scene.add(mesh);
  const box = new THREE.Box3(), feet = [], v = new THREE.Vector3();
  root.traverse(o => { if (o.isBone && /^(foot|toe)/i.test(o.name)) feet.push(o); });
  box.setFromObject(root); const floor = box.min.y, size = Math.max(box.max.x - box.min.x, box.max.z - box.min.z);
  return {
    mesh,
    update() {
      if (!feet.length) { box.getCenter(v); mesh.position.set(v.x, floor + 0.002, v.z); mesh.scale.setScalar(size * 0.9); return; }
      let x = 0, z = 0, y = 9; for (const f of feet) { f.getWorldPosition(v); x += v.x; z += v.z; y = Math.min(y, v.y); }
      x /= feet.length; z /= feet.length;
      const lift = Math.max(0, y - floor - 0.08), k = 1 / (1 + lift * 4);   // in a jump the shadow shrinks and fades
      mesh.position.set(x, floor + 0.002, z); mesh.scale.setScalar(size * 0.75 * (1 + lift)); mesh.material.opacity = k;
    },
    dispose() { scene.remove(mesh); mesh.geometry.dispose(); mesh.material.dispose(); tex.dispose(); }
  };
}
