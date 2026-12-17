// Weights viewer (Workbench 🦴): weight colours, per-spot bone list and the Problems counts, on a small skinned strip.
// Read-only tool: it must leave the model's geometry and materials exactly as they were after Done. Edgar 2026-12-17.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from './public/vendor/three/build/three.module.js';
import { heat, boneColour, influences, boneWeights, weightReport, colours, niceBone, createWeights, UNWEIGHTED } from './public/mf-weights.js';

function strip() {   // 4 points: fully bone 0, half/half, fully bone 1, and one with no weight at all
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 0, 1, 0, 0, 2, 0, 1, 1, 0], 3));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute([0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0], 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute([1, 0, 0, 0, 0.5, 0.5, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0], 4));
  g.setIndex([0, 1, 3, 1, 2, 3]);
  return g;
}
function rigged() {
  const a = new THREE.Bone(), b = new THREE.Bone(); a.name = 'upperarm.L'; b.name = 'forearm.L'; b.position.y = 1; a.add(b);
  const m = new THREE.SkinnedMesh(strip(), new THREE.MeshStandardMaterial()); m.add(a); m.bind(new THREE.Skeleton([a, b]));
  const root = new THREE.Group(); root.add(m); root.updateMatrixWorld(true); return { root, mesh: m, a, b };
}

test('heat runs blue to red, bone colours differ and are never the unweighted pink', () => {
  assert.ok(heat(0)[2] > heat(0)[0]); assert.ok(heat(1)[0] > heat(1)[2]); assert.deepEqual(heat(-1), heat(0)); assert.deepEqual(heat(2), heat(1));
  const cs = Array.from({ length: 30 }, (_, i) => boneColour(i).map(v => v.toFixed(2)).join());
  assert.equal(new Set(cs).size, 30);
  for (let i = 0; i < 60; i++) { const c = boneColour(i); assert.ok(Math.hypot(c[0] - UNWEIGHTED[0], c[1] - UNWEIGHTED[1], c[2] - UNWEIGHTED[2]) > 0.25, 'bone ' + i); }
});

test('influences, bone weights and the problem report read the skin', () => {
  const g = strip();
  assert.deepEqual(influences(g, 0), [{ bone: 0, w: 1 }]);
  assert.deepEqual(influences(g, 1).map(x => x.bone).sort(), [0, 1]);
  assert.equal(influences(g, 3).length, 0);
  const w = boneWeights(g, 1); assert.equal(w[0], 0); assert.equal(w[1], 0.5); assert.equal(w[2], 1); assert.ok(Number.isNaN(w[3]));
  const r = weightReport(g, 3); assert.equal(r.unweighted, 1); assert.equal(r.over4, 0); assert.deepEqual([...r.used], [1, 1, 0]);
  const c = colours(g, 'one', 1); assert.equal(c.length, 12); assert.ok(c[6] > c[8], 'fully weighted = red'); assert.ok(c[9] > 0.9 && c[11] > 0.5, 'unweighted = pink');
  const all = colours(g, 'all'); assert.equal(all.length, 12);
});

test('bone names read as words', () => {
  assert.equal(niceBone('upperarm.L'), 'Upperarm (left)');
  assert.equal(niceBone('mixamorig:RightForeArm'), 'Right fore arm');
  assert.equal(niceBone('spine_02'), 'Spine 02');
  assert.equal(niceBone('neck'), 'Neck');
  assert.equal(niceBone('forearmL'), 'Forearm (left)');   // three drops the dot: forearm.L loads as forearmL
  assert.equal(niceBone('HEAD'), 'Head');
});

test('viewer: start colours the model, bend test turns the bone, Done puts everything back', () => {
  const { root, mesh, a, b } = rigged(), scene = new THREE.Scene(); scene.add(root);
  const before = { mat: mesh.material, attrs: Object.keys(mesh.geometry.attributes).sort(), q: b.quaternion.clone() };
  const canvas = { addEventListener() {}, getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }) };
  globalThis.requestAnimationFrame = () => 1; globalThis.cancelAnimationFrame = () => {};
  let stopped = 0;
  const w = createWeights({ THREE, el: { hidden: true, textContent: '', append() {} }, camera: new THREE.PerspectiveCamera(), canvas, scene, stopAnims: () => stopped++ });
  assert.equal(w.attach(root), true); assert.deepEqual(w.bones.map(x => x.name), ['upperarm.L', 'forearm.L']);
  assert.equal(w.bones[w.pick].name, 'forearm.L', 'opens on the left forearm');
  assert.equal(w.report.unweighted, 1);
  w.start(); assert.equal(w.on, true); assert.notEqual(mesh.material, before.mat); assert.ok(mesh.geometry.attributes.mfC);
  assert.ok(scene.children.length > 1, 'bones drawn over the model');
  w.bendTo(90, 'x'); assert.equal(stopped, 1); assert.ok(b.quaternion.angleTo(before.q) > 1.5);
  w.setPick(0); assert.ok(b.quaternion.angleTo(before.q) < 1e-6, 'picking another bone puts the bent one back');
  w.bendTo(45); w.stop();
  assert.equal(w.on, false); assert.equal(mesh.material, before.mat); assert.deepEqual(Object.keys(mesh.geometry.attributes).sort(), before.attrs);
  assert.ok(a.quaternion.angleTo(new THREE.Quaternion()) < 1e-6); assert.deepEqual(scene.children, [root]);
});

test('a model with no skeleton has no weights', () => {
  const w = createWeights({ THREE, el: { hidden: true }, camera: new THREE.PerspectiveCamera(), canvas: { addEventListener() {} }, scene: new THREE.Scene() });
  const g = new THREE.Group(); g.add(new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial()));
  assert.equal(w.attach(g), false); assert.equal(w.available, false); w.start(); assert.equal(w.on, false);
});
