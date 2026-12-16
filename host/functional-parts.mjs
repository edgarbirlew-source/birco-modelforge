// Structural evidence only; not a visual or publishing verdict. Pass an
// immutable, server-owned part plan, not untrusted options or GLB extras.
import { createHash } from 'node:crypto';

export const FUNCTIONAL_PARTS_VERSION = 1;

const FLOAT = 5126;
const EPSILON = 1e-6;
const COMP = {5121: [1, 'getUint8'], 5123: [2, 'getUint16'], 5125: [4, 'getUint32'], 5126: [4, 'getFloat32']};
const WIDTH = {SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16};
const validId = value => typeof value === 'string' && /^[a-z][a-z0-9_]{0,63}$/.test(value);
const uint = value => Number.isSafeInteger(value) && value >= 0;
const at = (array, index) => uint(index) && Array.isArray(array) ? array[index] : undefined;
const fail = reason => { throw new Error(reason); };
const equal = (a, b) => a.every((x, i) => Math.abs(x - b[i]) < EPSILON);
const different = (a, b) => !equal(a, b);

const HUMANOID_MOTIONS = ['move_head', 'move_left_arm', 'move_right_arm', 'move_left_leg', 'move_right_leg'];
const HUMANOID_FACE = ['open_mouth', 'blink_left', 'blink_right', 'raise_left_brow', 'raise_right_brow', 'smile', 'look_left', 'look_right', 'talk'];
const REQUIRED = {
  humanoid: {parts: ['body', 'face'], controls: [
    ...HUMANOID_MOTIONS.map(id => [id, 'joint', 'body']),
    ...HUMANOID_FACE.map(id => [id, 'morph', 'face']),
  ]},
  road_vehicle: {parts: ['body', 'hood', 'left_door', 'right_door'], controls: [
    ['open_hood', 'hinge', 'hood'], ['open_left_door', 'hinge', 'left_door'],
    ['open_right_door', 'hinge', 'right_door'],
  ]},
  building: {parts: ['structure'], controls: []},
  terrain: {parts: ['ground'], controls: []},
  static: {parts: [], controls: []},
};

function parseGlb(bytes) {
  if (bytes.length < 20 || bytes.readUInt32LE(0) !== 0x46546c67 ||
      bytes.readUInt32LE(4) !== 2 || bytes.readUInt32LE(8) !== bytes.length) fail('Expected a complete GLB 2.0.');
  let offset = 12, json = null, bin = null;
  while (offset < bytes.length) {
    if (offset + 8 > bytes.length) fail('Truncated GLB chunk header.');
    const length = bytes.readUInt32LE(offset);
    const kind = bytes.readUInt32LE(offset + 4);
    const end = offset + 8 + length;
    if (length % 4 || end > bytes.length) fail('Invalid chunk bounds.');
    const data = bytes.subarray(offset + 8, end);
    if (offset === 12 && kind === 0x4e4f534a) json = JSON.parse(data.toString('utf8'));
    else if (kind === 0x004e4942 && bin === null) bin = data;
    else fail('Unsupported GLB chunk layout.');
    offset = end;
  }
  if (json?.asset?.version !== '2.0' || !bin || json.buffers?.length !== 1 ||
      json.buffers[0]?.uri !== undefined || !uint(json.buffers[0]?.byteLength) ||
      json.buffers[0].byteLength > bin.length || bin.length - json.buffers[0].byteLength > 3 ||
      json.extensionsRequired?.length) fail('Only uncompressed, self-contained glTF 2.0 is supported by this contract.');
  return {json, bin};
}

function accessor({json, bin}, index, type, allowed) {
  const a = at(json.accessors, index);
  const v = at(json.bufferViews, a?.bufferView);
  if (!a || !v || a.type !== type || !allowed.includes(a.componentType) || a.sparse || a.normalized ||
      !uint(a.count) || !a.count || v.buffer !== 0 || v.extensions ||
      !uint(v.byteOffset ?? 0) || !uint(v.byteLength) || !uint(a.byteOffset ?? 0)) fail('Missing, invalid or unsupported ' + type + ' accessor.');
  const [size, read] = COMP[a.componentType];
  const width = WIDTH[type];
  const stride = v.byteStride ?? size * width;
  const start = (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
  const end = start + (a.count - 1) * stride + size * width;
  if (!uint(stride) || stride < size * width || stride % size || start % size ||
      end > (v.byteOffset ?? 0) + v.byteLength || (v.byteOffset ?? 0) + v.byteLength > json.buffers[0].byteLength) fail('Accessor exceeds embedded buffer.');
  const data = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
  return {
    count: a.count,
    index,
    span: [start, end, stride],
    row(i) {
      if (!uint(i) || i >= a.count) fail('Accessor read exceeds declared count.');
      const values = Array.from({length: width}, (_, j) => data[read](start + i * stride + j * size, true));
      if (!values.every(Number.isFinite)) fail('Accessor contains non-finite data.');
      return values;
    },
  };
}

function geometry(glb, primitive) {
  if ((primitive.mode ?? 4) !== 4 || primitive.extensions) fail('Expected an uncompressed triangle primitive.');
  const pos = accessor(glb, primitive.attributes?.POSITION, 'VEC3', [FLOAT]);
  const indices = primitive.indices === undefined ? null : accessor(glb, primitive.indices, 'SCALAR', [5121, 5123, 5125]);
  const count = indices?.count ?? pos.count;
  if (count < 3 || count % 3 !== 0) fail('Primitive has no complete triangles.');
  let solid = false;
  for (let i = 0; i < count; i += 3) {
    const [a, b, c] = [0, 1, 2].map(j => pos.row(indices ? indices.row(i + j)[0] : i + j));
    const [u, v, w] = b.map((value, j) => value - a[j]);
    const [x, y, z] = c.map((value, j) => value - a[j]);
    if (Math.hypot(v*z-w*y, w*x-u*z, u*y-v*x) > 1e-12) solid = true;
  }
  if (!solid) fail('Primitive has only degenerate triangles.');
  return pos;
}

// Reject unreachable bindings, scene cycles, or ambiguous multiple parents.
// An iterative walk keeps deep upload hierarchies off the JS call stack.
function hierarchy(json) {
  const scene = at(json.scenes, json.scene ?? 0);
  if (!Array.isArray(scene?.nodes) || !scene.nodes.length) fail('Active scene is missing or empty.');
  const pending = scene.nodes.map(i => [i, null]);
  const parents = new Map();
  while (pending.length) {
    const [index, parent] = pending.pop();
    const node = at(json.nodes, index);
    if (!node || parents.has(index)) fail('Active scene has invalid nodes, cycles, or multiple parents.');
    parents.set(index, parent);
    if (node.children !== undefined && !Array.isArray(node.children)) fail('Invalid children list.');
    for (const child of node.children ?? []) pending.push([child, index]);
  }
  return parents;
}

function asProvidedIds(xs) {
  if (!Array.isArray(xs) || !xs.every(validId) || new Set(xs).size !== xs.length) fail('Inventory must be a list of unique semantic IDs.');
  return xs;
}

function requiredProfile(plan, json, parents) {
  const profile = Object.hasOwn(REQUIRED, plan.category) && REQUIRED[plan.category];
  if (!profile) fail('Category not classified by a supported profile.');
  // Variable parts cannot be waived merely because generation missed them:
  // the builder supplies a closed inventory from reference / explicit design.
  const inv = plan.inventory;
  if (inv?.status !== 'known') fail('Asset inventory is unknown; no static or category exemption inferred.');
  const parts = new Set(profile.parts);
  const controls = [...profile.controls];
  function add(id) {
    if (parts.has(id)) fail('Variable part IDs must be distinct from base parts and each other.');
    parts.add(id);
  }
  if (plan.category === 'humanoid') {
    if (!['present', 'absent'].includes(inv.hair)) fail('Record whether hair is present, not unknown.');
    if (inv.hair === 'present') add('hair');
    for (const id of asProvidedIds(inv.clothing)) add(id);
  }
  if (plan.category === 'building') {
    if (!Array.isArray(inv.openings)) fail('Building openings inventory must be explicit, including empty.');
    for (const opening of inv.openings) {
      const {id, kind} = typeof opening === 'string' ? {id: opening, kind: 'hinge'} : opening ?? {};
      if (!validId(id) || !['hinge', 'slide'].includes(kind)) fail('Invalid hinged or sliding opening.');
      add(id);
      controls.push(['open_' + id, kind, id]);
    }
  }
  for (const id of asProvidedIds(inv.additionalParts)) add(id);
  if (!parts.size) fail('A known static asset still needs at least one editable mesh part.');
  if (['static', 'terrain'].includes(plan.category) && typeof inv.staticReason !== 'string') fail('Explicit static applicability is required.');
  if (['static', 'terrain'].includes(plan.category) && !inv.staticReason.trim()) fail('Explicit static applicability is required.');
  if (['static', 'terrain'].includes(plan.category) && (
    [...parents.keys()].some(index => json.nodes[index].skin !== undefined) ||
    (json.animations ?? []).some(clip => clip.channels?.some(channel => parents.has(channel.target?.node)))
  )) fail('Active skin or animation contradicts verified-static applicability.');
  return {parts, controls};
}

function requireChangingClip(glb, clipIndex, node, path) {
  const clip = at(glb.json.animations, clipIndex);
  const channel = clip?.channels?.[0];
  if (clip?.channels?.length !== 1 || channel?.target?.node !== node || channel?.target?.path !== path) {
    fail('Expected a dedicated clip targeting only the specified transform.');
  }
  const sampler = at(clip.samplers, channel.sampler);
  if (!sampler || !['LINEAR', 'STEP'].includes(sampler.interpolation ?? 'LINEAR')) fail('Unsupported operation interpolation.');
  const time = accessor(glb, sampler.input, 'SCALAR', [FLOAT]);
  const vals = accessor(glb, sampler.output, path === 'rotation' ? 'VEC4' : 'VEC3', [FLOAT]);
  if (time.count !== vals.count || time.count < 2 || time.row(0)[0] < 0) fail('Operation needs two timed transform samples.');
  let changing = false, last = -Infinity;
  const rest = vals.row(0);
  for (let i = 0; i < time.count; i++) {
    const [t] = time.row(i);
    if (t <= last) fail('Operation time must increase.');
    last = t;
    const values = vals.row(i);
    if (path === 'rotation' && Math.abs(Math.hypot(...values) - 1) > 1e-3) fail('Operation quaternion is not normalized.');
    if (path === 'rotation' ? Math.abs(rest.reduce((sum, x, j) => sum + x * values[j], 0)) < 1 - EPSILON : different(rest, values)) changing = true;
  }
  if (!changing) fail('Operation records no actual transform change.');
}

function checkJoint(glb, primitives, meshNode, joint, parents) {
  const skin = at(glb.json.skins, meshNode.skin);
  const slot = skin?.joints?.indexOf(joint) ?? -1;
  if (slot < 0 || !parents.has(joint) || new Set(skin.joints).size !== skin.joints.length ||
      skin.joints.some(index => !parents.has(index))) fail('Joint is not part of a valid active skin.');
  if (skin.inverseBindMatrices !== undefined) {
    const matrices = accessor(glb, skin.inverseBindMatrices, 'MAT4', [FLOAT]);
    if (matrices.count !== skin.joints.length) fail('Inverse bind matrix count disagrees with the skin.');
    for (let i = 0; i < matrices.count; i++) matrices.row(i);
  }
  let bound = false;
  for (const {p, pos} of primitives) {
    const j = accessor(glb, p.attributes.JOINTS_0, 'VEC4', [5121, 5123]);
    const w = accessor(glb, p.attributes.WEIGHTS_0, 'VEC4', [FLOAT]);
    if (p.attributes.JOINTS_1 !== undefined || p.attributes.WEIGHTS_1 !== undefined ||
        j.count !== pos.count || w.count !== pos.count) fail('Unsupported or mismatched skin attributes.');
    for (let i = 0; i < j.count; i++) {
      const indices = j.row(i), weights = w.row(i);
      if (indices.some(idx => idx >= skin.joints.length) || weights.some(x => x < 0 || x > 1) ||
          Math.abs(weights.reduce((sum, x) => sum + x, 0) - 1) > 1e-3) fail('Invalid or unnormalized vertex weights.');
      if (indices.some((idx, k) => idx === slot && weights[k] > EPSILON)) bound = true;
    }
  }
  if (!bound) fail('Joint has no weighted vertices on this mesh.');
}

function checkMorph(glb, primitives, mesh, index, label) {
  if (!uint(index) || mesh.extras?.targetNames?.[index] !== label ||
      mesh.extras.targetNames.indexOf(label) !== mesh.extras.targetNames.lastIndexOf(label)) fail('Expected one named facial target at the declared slot.');
  let moving = false;
  for (const {p, pos} of primitives) {
    const a = accessor(glb, at(p.targets, index)?.POSITION, 'VEC3', [FLOAT]);
    if (a.count !== pos.count) fail('Facial target and mesh have different vertex counts.');
    for (let i = 0; i < a.count; i++) if (a.row(i).some(v => Math.abs(v) > EPSILON)) moving = true;
  }
  if (!moving) fail('Facial target has no actual displacement.');
}

/**
 * Future consumers must combine this result with preview/pose/render QA.
 * The plan contract: {version:1, sha256, category, inventory,
 *   parts:[{id,node}], operations:[{id,kind,part,clip?,joint?,target?}] }.
 * inventory: {status:'known', additionalParts:[], hair?, clothing?,
 *             openings?, staticReason?}; trusted source, never export extras.
 * A map of compiler-owned semantic IDs to exact exported nodes is required.
 */
export function evaluateFunctionalParts(glbBytes, plan) {
  let sha256 = null;
  const failures = [];
  const record = (code, detail, part) => failures.push({code, detail, ...(part === undefined ? {} : {part})});
  const result = () => ({version: FUNCTIONAL_PARTS_VERSION, status: failures.length ? 'incomplete' : 'verified', sha256, failures});
  let glb, parents, profile;
  try {
    if (!(glbBytes instanceof Uint8Array)) fail('Expected GLB bytes.');
    // Snapshot to prevent the checked bytes changing beneath their digest.
    const bytes = Buffer.from(glbBytes);
    sha256 = createHash('sha256').update(bytes).digest('hex');
    glb = parseGlb(bytes);
    parents = hierarchy(glb.json);
  } catch (e) {
    record('INVALID_EXPORT', e.message);
    return result();
  }
  try {
    if (plan?.version !== FUNCTIONAL_PARTS_VERSION || plan.sha256 !== sha256) fail('Missing plan or plan hash does not match these export bytes.');
    profile = requiredProfile(plan, glb.json, parents);
    if (!Array.isArray(plan.parts) || !Array.isArray(plan.operations)) fail('Expected arrays of part and operation bindings.');
  } catch (e) {
    record('INVALID_PLAN', e.message);
    return result();
  }
  const {json} = glb;
  const bindings = new Map(), nodeOwners = new Map(), materialOwners = new Map(), positions = [];
  for (const b of plan.parts) {
    const id = b?.id;
    try {
      if (!profile.parts.has(id) || bindings.has(id)) fail('Undeclared or duplicate semantic part.');
      const node = at(json.nodes, b.node), mesh = at(json.meshes, node?.mesh);
      if (!parents.has(b.node) || !Array.isArray(mesh?.primitives) || !mesh.primitives.length) fail('Binding does not point to visible scene mesh geometry.');
      if (nodeOwners.has(b.node)) fail('Node already owned by ' + nodeOwners.get(b.node) + '.');
      const primitives = [];
      for (const p of mesh.primitives) {
        if (!at(json.materials, p.material)) fail('Part has no isolated editable material.');
        if (materialOwners.has(p.material) && materialOwners.get(p.material) !== id) fail('Material shared with ' + materialOwners.get(p.material) + '.');
        const pos = geometry(glb, p);
        if (positions.some(({span, owner, index}) => owner !== id &&
            (pos.index === index || equal(pos.span, span)))) fail('Position data shared by different semantic parts.');
        primitives.push({p, pos});
      }
      for (const {p, pos} of primitives) {
        materialOwners.set(p.material, id);
        positions.push({...pos, owner: id});
      }
      nodeOwners.set(b.node, id);
      bindings.set(id, {node, mesh, primitives, index: b.node});
    } catch (e) { record('INVALID_PART', e.message, id); }
  }
  for (const id of profile.parts) if (!bindings.has(id)) record('MISSING_PART', 'Required part not verified.', id);
  for (const i of parents.keys()) if (json.nodes[i].mesh !== undefined && !nodeOwners.has(i)) {
    record('UNBOUND_MESH', 'Scene node ' + i + ' has geometry not covered by the semantic inventory.');
  }

  const requirements = new Map(profile.controls.map(spec => [spec[0], spec]));
  const used = new Set(), controls = new Set();
  for (const op of plan.operations) {
    const [, mandatoryKind, mandatoryPart] = requirements.get(op?.id) ?? [];
    const kind = mandatoryKind ?? op?.kind, id = mandatoryPart ?? op?.part;
    const part = bindings.get(id);
    try {
      if (!validId(op?.id) || controls.has(op.id) || !part || kind !== op.kind || id !== op.part) fail('Operation is duplicated, unbound or does not match the required part and type.');
      let ownership;
      if (kind === 'hinge' || kind === 'slide') {
        if (part.node.skin !== undefined || part.node.matrix !== undefined || !Array.isArray(part.node.translation) ||
            part.node.translation.length !== 3 || !part.node.translation.every(Number.isFinite)) fail('Rigid operation requires an explicit local pivot.');
        for (const other of nodeOwners.keys()) {
          if (other === part.index) continue;
          let p = parents.get(other);
          while (p !== null && p !== part.index) p = parents.get(p);
          if (p === part.index) fail('Moving this part also moves a different editable part.');
        }
        for (const i of parents.keys()) {
          const skin = at(json.skins, json.nodes[i].skin);
          for (const joint of skin?.joints ?? []) {
            if (!parents.has(joint)) fail('Active skin has an invalid joint.');
            let p = joint;
            while (p !== null && p !== part.index) p = parents.get(p);
            if (p === part.index) fail('Rigid operation would also move a skin joint.');
          }
        }
        requireChangingClip(glb, op.clip, part.index, kind === 'hinge' ? 'rotation' : 'translation');
        ownership = kind + ':' + part.index;
      } else if (kind === 'joint') {
        checkJoint(glb, part.primitives, part.node, op.joint, parents);
        requireChangingClip(glb, op.clip, op.joint, 'rotation');
        ownership = 'joint:' + op.joint;
      } else if (kind === 'morph') {
        checkMorph(glb, part.primitives, part.mesh, op.target, op.id);
        ownership = 'morph:' + part.index + ':' + op.target;
      } else fail('Unsupported control type.');
      if (used.has(ownership)) fail('Another control already claims this exact target.');
      used.add(ownership);
      controls.add(op.id);
    } catch (e) { record('INVALID_CONTROL', (op?.id ?? 'unknown') + ': ' + e.message, id); }
  }
  for (const [id, , part] of requirements.values()) if (!controls.has(id)) {
    record('MISSING_CONTROL', 'Required control not verified: ' + id + '.', part);
  }
  return result();
}
