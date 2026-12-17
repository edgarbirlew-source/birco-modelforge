/* Only use authored glTF position targets that can actually deform this mesh.
   A face name alone isn't a rig, and a body skeleton can't supply missing deltas. */
const MIN_DELTA = 1e-8;
function movesPositions(geometry, index) {
  const base = geometry?.attributes?.position;
  const target = geometry?.morphAttributes?.position?.[index];
  if (!base || !target || base.itemSize !== 3 || target.itemSize !== 3 ||
      !Number.isSafeInteger(base.count) || base.count < 1 || target.count !== base.count) return false;
  const relative = geometry.morphTargetsRelative === true;
  let moved = false;
  for (let i = 0; i < base.count; i++) {
    const x = target.getX(i) - (relative ? 0 : base.getX(i));
    const y = target.getY(i) - (relative ? 0 : base.getY(i));
    const z = target.getZ(i) - (relative ? 0 : base.getZ(i));
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) return false;
    moved ||= Math.abs(x) > MIN_DELTA || Math.abs(y) > MIN_DELTA || Math.abs(z) > MIN_DELTA;
  }
  return moved;
}

export function bindFaceMorphs(root, names) {
  const bindings = new Map(), checked = new WeakMap();
  root?.traverse(mesh => {
    const dictionary = mesh.morphTargetDictionary, values = mesh.morphTargetInfluences, geometry = mesh.geometry;
    if (!mesh.isMesh || !dictionary || !values || !geometry) return;
    let validity = checked.get(geometry);
    if (!validity) checked.set(geometry, validity = new Map());
    for (const name of names) {
      if (!Object.hasOwn(dictionary, name)) continue;
      const i = dictionary[name];
      if (!Number.isInteger(i) || i < 0 || i >= values.length || !Number.isFinite(values[i])) continue;
      if (!validity.has(i)) validity.set(i, movesPositions(geometry, i));
      if (!validity.get(i)) continue;
      if (!bindings.has(name)) bindings.set(name, []);
      const list = bindings.get(name);
      list.push({ mesh, index: i, rest: values[i] });
    }
  });
  return bindings;
}

export function applyFaceMorph(bindings, name, value) {
  if (!Number.isFinite(value)) return;
  for (const { mesh, index } of bindings.get(name) ?? [])
    mesh.morphTargetInfluences[index] = value;
}

export function restoreFaceMorphs(bindings, names = bindings.keys()) {
  for (const name of names)
    for (const { mesh, index, rest } of bindings.get(name) ?? [])
      mesh.morphTargetInfluences[index] = rest;
}
