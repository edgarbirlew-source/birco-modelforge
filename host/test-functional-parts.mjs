import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { evaluateFunctionalParts } from './functional-parts.mjs';

function fixture(category = 'road_vehicle') {
  const json = {asset: {version: '2.0'}, scene: 0, scenes: [{nodes: []}], nodes: [],
    meshes: [], materials: [], animations: [], skins: [], accessors: [], bufferViews: [], buffers: [{byteLength: 0}]};
  const data = [];
  const plan = {version: 1, category, inventory: {status: 'known', additionalParts: []}, parts: [], operations: []};
  function rows(values, type, componentType = 5126) {
    while (data.length % 4) data.push(0);
    const start = data.length;
    const bytes = Buffer.alloc(values.flat().length * (componentType === 5126 ? 4 : 1));
    values.flat().forEach((value, i) => {
      if (componentType === 5126) bytes.writeFloatLE(value, i * 4);
      else bytes.writeUInt8(value, i);
    });
    data.push(...bytes);
    const bufferView = json.bufferViews.length;
    json.bufferViews.push({buffer: 0, byteOffset: start, byteLength: bytes.length});
    return json.accessors.push({bufferView, componentType, type, count: values.length}) - 1;
  }
  function node(value) {
    const i = json.nodes.push(value) - 1;
    json.scenes[0].nodes.push(i);
    return i;
  }
  function part(id) {
    const material = json.materials.push({pbrMetallicRoughness: {baseColorFactor: [1, 1, 1, 1]}}) - 1;
    const POSITION = rows([[0, 0, 0], [1, 0, 0], [0, 1, 0]], 'VEC3');
    const mesh = json.meshes.push({primitives: [{material, attributes: {POSITION}}]}) - 1;
    const n = node({mesh, translation: [0, 0, 0]});
    plan.parts.push({id, node: n});
    return n;
  }
  function rotation(target) {
    const input = rows([[0], [1]], 'SCALAR');
    const output = rows([[0, 0, 0, 1], [0, 0, Math.SQRT1_2, Math.SQRT1_2]], 'VEC4');
    return json.animations.push({samplers: [{input, output}], channels: [{sampler: 0, target: {node: target, path: 'rotation'}}]}) - 1;
  }
  function hinge(id, partId, n) {
    plan.operations.push({id, part: partId, kind: 'hinge', clip: rotation(n)});
  }
  function bytes() {
    while (data.length % 4) data.push(0);
    json.buffers[0].byteLength = data.length;
    let js = Buffer.from(JSON.stringify(json));
    js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]);
    const out = Buffer.alloc(28 + js.length + data.length);
    out.writeUInt32LE(0x46546c67, 0);
    out.writeUInt32LE(2, 4);
    out.writeUInt32LE(out.length, 8);
    out.writeUInt32LE(js.length, 12);
    out.writeUInt32LE(0x4e4f534a, 16);
    js.copy(out, 20);
    out.writeUInt32LE(data.length, 20 + js.length);
    out.writeUInt32LE(0x004e4942, 24 + js.length);
    Buffer.from(data).copy(out, 28 + js.length);
    return out;
  }
  function evaluate() {
    const glb = bytes();
    plan.sha256 = createHash('sha256').update(glb).digest('hex');
    return evaluateFunctionalParts(glb, plan);
  }
  return {json, plan, rows, node, part, rotation, hinge, bytes, evaluate};
}

function vehicle() {
  const f = fixture();
  f.part('body');
  for (const part of ['hood', 'left_door', 'right_door']) f.hinge('open_' + part, part, f.part(part));
  return f;
}

function humanoid() {
  const f = fixture('humanoid');
  f.plan.inventory.hair = 'present';
  f.plan.inventory.clothing = ['shirt'];
  const body = f.part('body'), face = f.part('face');
  f.part('hair');
  f.part('shirt');
  const primitives = f.json.meshes[f.json.nodes[body].mesh].primitives;
  const p = primitives[0];
  const motions = ['move_head', 'move_left_arm', 'move_right_arm', 'move_left_leg', 'move_right_leg'];
  const joints = motions.map(name => f.node({name}));
  f.json.nodes[body].skin = 0;
  f.json.skins.push({joints});
  p.attributes.POSITION = f.rows([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [0, 1, 1]], 'VEC3');
  p.attributes.JOINTS_0 = f.rows([[0, 0, 0, 0], [1, 0, 0, 0], [2, 0, 0, 0], [3, 0, 0, 0], [4, 0, 0, 0], [4, 0, 0, 0]], 'VEC4', 5121);
  p.attributes.WEIGHTS_0 = f.rows(Array.from({length: 6}, () => [1, 0, 0, 0]), 'VEC4');
  motions.forEach((id, i) => f.plan.operations.push({id, kind: 'joint', part: 'body', joint: joints[i], clip: f.rotation(joints[i])}));
  const targetNames = ['open_mouth', 'blink_left', 'blink_right', 'raise_left_brow', 'raise_right_brow', 'smile', 'look_left', 'look_right', 'talk'];
  const faceMesh = f.json.meshes[f.json.nodes[face].mesh];
  faceMesh.extras = {targetNames};
  faceMesh.primitives[0].targets = targetNames.map((id, target) => {
    f.plan.operations.push({id, kind: 'morph', part: 'face', target});
    return {POSITION: f.rows([[0, 0.1 * (target + 1), 0], [0, 0, 0], [0, 0, 0]], 'VEC3')};
  });
  return f;
}

function expectFailure(f, code, part) {
  const verdict = f.evaluate();
  assert.equal(verdict.status, 'incomplete');
  assert.ok(verdict.failures.some(failure => failure.code === code && (part === undefined || failure.part === part)), JSON.stringify(verdict));
  return verdict;
}

test('verifies exact structural evidence of a vehicle with independently moving hood and doors', () => {
  const f = vehicle();
  assert.deepEqual(f.evaluate(), {version: 1, status: 'verified', sha256: f.plan.sha256, failures: []});
});

test('rejects a different export after part plan was issued', () => {
  const f = vehicle();
  f.evaluate();
  f.json.nodes[0].name = 'changed';
  assert.equal(evaluateFunctionalParts(f.bytes(), f.plan).failures[0].code, 'INVALID_PLAN');
});

test('rejects malformed GLB and invalid embedded accessor ranges', () => {
  assert.equal(evaluateFunctionalParts(Buffer.alloc(20), {}).failures[0].code, 'INVALID_EXPORT');
  const f = vehicle();
  f.json.bufferViews[0].byteLength = 1;
  expectFailure(f, 'INVALID_PART', 'body');
});

test('does not credit semantic labels or a triangle count for actual independently editable parts', () => {
  const f = fixture();
  const body = f.part('body');
  f.json.nodes[body].extras = {mf_parts: ['hood', 'left_door', 'right_door']};
  expectFailure(f, 'MISSING_PART', 'hood');
});

test('rejects a shared material and aliased position data', () => {
  const m = vehicle();
  m.json.meshes[1].primitives[0].material = 0;
  expectFailure(m, 'INVALID_PART', 'hood');
  const p = vehicle();
  const shadowAccessor = p.json.accessors.push({...p.json.accessors[0]}) - 1;
  p.json.meshes[1].primitives[0].attributes.POSITION = shadowAccessor;
  expectFailure(p, 'INVALID_PART', 'hood');
});

test('rejects painted-in parts, degenerate geometry and unaccounted scene meshes', () => {
  const degenerate = vehicle();
  degenerate.json.meshes[1].primitives[0].attributes.POSITION =
    degenerate.rows([[0, 0, 0], [1, 0, 0], [2, 0, 0]], 'VEC3');
  expectFailure(degenerate, 'INVALID_PART', 'hood');
  const f = vehicle();
  f.node({mesh: 0});
  expectFailure(f, 'UNBOUND_MESH');
});

test('rejects named open control with no effective rotation', () => {
  const f = vehicle();
  f.json.animations[0].samplers[0].output = f.rows([[0, 0, 0, 1], [0, 0, 0, -1]], 'VEC4');
  expectFailure(f, 'INVALID_CONTROL', 'hood');
});

test('rejects a hinge that also moves another independently editable part', () => {
  const f = vehicle();
  f.json.scenes[0].nodes = [0, 1, 3];
  f.json.nodes[1].children = [2];
  expectFailure(f, 'INVALID_CONTROL', 'hood');
});

test('requires known category and explicit static applicability', () => {
  const f = fixture('other');
  f.part('prop');
  expectFailure(f, 'INVALID_PLAN');
  f.plan.category = 'static';
  f.plan.inventory.additionalParts = ['prop'];
  expectFailure(f, 'INVALID_PLAN');
  f.plan.inventory.staticReason = 'Solid one-piece decorative prop; no moving features in design.';
  assert.equal(f.evaluate().status, 'verified');
  f.plan.inventory.status = 'unknown';
  expectFailure(f, 'INVALID_PLAN');
});

test('supports an explicitly static terrain surface, still with editable material', () => {
  const f = fixture('terrain');
  f.plan.inventory.staticReason = 'Land surface only; no moving components.';
  f.part('ground');
  assert.equal(f.evaluate().status, 'verified');
});

test('requires separately bound openings from a building plan', () => {
  const f = fixture('building');
  f.part('structure');
  f.plan.inventory.openings = ['entry', 'window'];
  const entry = f.part('entry');
  f.hinge('open_entry', 'entry', entry);
  expectFailure(f, 'MISSING_PART', 'window');
  f.hinge('open_window', 'window', f.part('window'));
  assert.equal(f.evaluate().status, 'verified');
});

test('accepts a humanoid with real weighted joint control and nonzero facial targets', () => {
  assert.equal(humanoid().evaluate().status, 'verified');
});

test('does not conflate a 17-bone labeled body rig with real nonzero face shapes', () => {
  const f = humanoid();
  f.json.meshes[1].primitives[0].targets[0] = {POSITION: f.rows([[0, 0, 0], [0, 0, 0], [0, 0, 0]], 'VEC3')};
  expectFailure(f, 'INVALID_CONTROL', 'face');
});

test('rejects disconnected/fake joint bindings', () => {
  const f = humanoid();
  f.json.meshes[0].primitives[0].attributes.JOINTS_0 =
    f.rows(Array.from({length: 6}, () => [0, 0, 0, 0]), 'VEC4', 5121);
  expectFailure(f, 'INVALID_CONTROL', 'body');
});

test('requires actual apparel geometry, not exporter tag names alone', () => {
  const f = humanoid();
  f.json.nodes[0].extras = {mf_part: 'shirt', mf_layer: 'top', mf_option: 'shirt'};
  f.plan.parts = f.plan.parts.filter(p => p.id !== 'shirt');
  expectFailure(f, 'MISSING_PART', 'shirt');
});

test('rejects a moving asset reclassified as static', () => {
  const f = fixture('static');
  f.plan.inventory.staticReason = 'No moving features.';
  f.plan.inventory.additionalParts = ['prop'];
  f.rotation(f.part('prop'));
  expectFailure(f, 'INVALID_PLAN');
});

test('verifies a designated window slider as a translation, not a hinge', () => {
  const f = fixture('building');
  f.plan.inventory.openings = [{id: 'window', kind: 'slide'}];
  f.part('structure');
  const window = f.part('window');
  const clip = f.rotation(window);
  f.json.animations[clip].channels[0].target.path = 'translation';
  f.json.animations[clip].samplers[0].output = f.rows([[0, 0, 0], [1, 0, 0]], 'VEC3');
  f.plan.operations.push({id:'open_window', kind:'slide', part:'window', clip});
  assert.equal(f.evaluate().status, 'verified');
});
