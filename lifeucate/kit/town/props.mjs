/* Street props and trees. Invented shapes. Lamp tip is 3.2 m, bench seat is 0.45 m. */
import * as THREE from 'three';
import { Node, stamp, put } from './mesh.mjs';

const JOB = 'MF-UCATE-20261213-BLDG';

function asset(id, kind, nodes, extras) {
  return { id, job: JOB, kind, nodes, extras: Object.assign({ job: JOB, atlas: 'town-atlas-v1' }, extras) };
}

function clump(node, r, x, y, z, tile, seg) {
  node.sph(r, x, y, z, tile, { scale: [1.05, 0.82, 0.95], seg: seg || 10, segh: Math.max(6, (seg || 10) - 4), ao: 'none', under: 0.58, mode: 'stretch' });
}

export function tree(id, scale) {
  const body = new Node('body', 'paint');
  const s = scale || 1;
  body.cyl(0.16 * s, 0.26 * s, 1.05 * s, 0, 0.55 * s, 0, 'woodDark', { seg: 8, ao: 'ground', mode: 'stretch' });
  body.cyl(0.07 * s, 0.1 * s, 0.7 * s, 0.15 * s, 1.15 * s, 0.05 * s, 'woodDark', { seg: 6, ao: 'soft', mode: 'stretch', rot: [0, 0, -0.5] });
  body.cyl(0.06 * s, 0.09 * s, 0.6 * s, -0.12 * s, 1.2 * s, -0.08 * s, 'woodDark', { seg: 6, ao: 'soft', mode: 'stretch', rot: [0.2, 0, 0.6] });
  clump(body, 0.85 * s, 0, 1.7 * s, 0, 'foliageDark', 18);
  clump(body, 0.7 * s, 0.45 * s, 2.15 * s, 0.15 * s, 'foliage', 15);
  clump(body, 0.68 * s, -0.4 * s, 2.2 * s, -0.1 * s, 'foliage', 15);
  clump(body, 0.55 * s, 0.1 * s, 2.65 * s, 0.05 * s, 'foliageLite', 14);
  clump(body, 0.4 * s, -0.15 * s, 2.95 * s, -0.05 * s, 'foliageLite', 12);
  return asset(id, 'tree', [body], { scale: s });
}

export function hedge() {
  const body = new Node('body', 'paint');
  [[-0.55, 0.32], [0, 0.4], [0.55, 0.3]].forEach(([x, r], i) => {
    body.sph(r, x, r * 0.85, 0, i === 1 ? 'foliageLite' : 'foliage', { scale: [1.1, 0.75, 0.9], seg: 8, segh: 6, ao: 'ground', under: 0.7, mode: 'stretch' });
    body.sph(0.1, x + 0.15, r * 1.2, 0.12, i % 2 ? 'flower' : 'mustard', { seg: 5, segh: 4, ao: 'none', mode: 'stretch' });
  });
  return asset('hedge', 'prop', [body], {});
}

export function bench() {
  const body = new Node('body', 'paint');
  body.solid(1.5, 0.08, 0.42, 0, 0.45, 0, 'bench', { seg: 1, r: 0.03, ao: 'soft', su: 0.35, sv: 0.2 });
  body.solid(1.5, 0.42, 0.08, 0, 0.72, -0.18, 'bench', { seg: 1, r: 0.03, ao: 'soft' });
  [-0.62, 0.62].forEach((x) => {
    body.solid(0.08, 0.42, 0.4, x, 0.22, 0, 'iron', { seg: 1, r: 0.02, ao: 'ground' });
    body.solid(0.08, 0.08, 0.46, x, 0.06, 0, 'iron', { sharp: true, ao: 'ground' });
    body.cyl(0.04, 0.04, 0.38, x, 0.64, -0.28, 'iron', { seg: 6, ao: 'none' });
  });
  body.solid(1.35, 0.06, 0.06, 0, 0.9, -0.22, 'bench', { sharp: true, ao: 'none' });
  return asset('bench', 'prop', [body], { seat: 0.45 });
}

export function hydrant() {
  const body = new Node('body', 'paint');
  body.cyl(0.16, 0.18, 0.08, 0, 0.04, 0, 'iron', { seg: 10, ao: 'ground' });
  body.cyl(0.13, 0.15, 0.42, 0, 0.28, 0, 'hydrant', { seg: 12, ao: 'soft', mode: 'stretch' });
  body.cyl(0.16, 0.14, 0.08, 0, 0.52, 0, 'hydrant', { seg: 12, ao: 'none' });
  body.cyl(0.08, 0.08, 0.1, 0, 0.62, 0, 'steel', { seg: 8, ao: 'none' });
  body.sph(0.07, 0, 0.7, 0, 'steel', { seg: 8, segh: 6, ao: 'none', mode: 'stretch' });
  [-1, 1].forEach((s) => {
    body.cyl(0.045, 0.045, 0.16, s * 0.16, 0.34, 0, 'silver', { axis: 'x', seg: 8, ao: 'none' });
    body.sph(0.05, s * 0.24, 0.34, 0, 'steel', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  });
  return asset('hydrant', 'prop', [body], {});
}

export function lamp() {
  const body = new Node('body', 'paint'), bulb = new Node('lamp', 'lamp');
  body.cyl(0.18, 0.22, 0.08, 0, 0.04, 0, 'iron', { seg: 10, ao: 'ground' });
  body.cyl(0.05, 0.07, 2.7, 0, 1.4, 0, 'iron', { seg: 8, ao: 'soft', mode: 'stretch' });
  body.cyl(0.04, 0.04, 0.45, 0, 2.85, 0.12, 'iron', { seg: 6, ao: 'none', rot: [0.9, 0, 0] });
  bulb.sph(0.16, 0, 3.0, 0.28, 'lamp', { seg: 12, segh: 10, ao: 'none', mode: 'stretch' });
  body.cyl(0.2, 0.17, 0.08, 0, 3.16, 0.28, 'charcoal', { seg: 10, ao: 'none' });
  return asset('lamp', 'prop', [body, bulb], { tip: 3.2 });
}

export function bin() {
  const body = new Node('body', 'paint');
  body.cyl(0.28, 0.32, 0.7, 0, 0.4, 0, 'charcoal', { seg: 14, ao: 'ground', mode: 'stretch' });
  body.cyl(0.34, 0.34, 0.06, 0, 0.78, 0, 'charcoal', { seg: 14, ao: 'none' });
  body.cyl(0.08, 0.08, 0.28, 0.22, 0.7, 0, 'silver', { seg: 8, ao: 'none', rot: [0, 0, 0.7] });
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    body.solid(0.04, 0.55, 0.06, Math.cos(a) * 0.3, 0.4, Math.sin(a) * 0.3, 'iron', { sharp: true, ao: 'soft' });
  }
  const rim = new THREE.TorusGeometry(0.27, 0.03, 6, 14);
  rim.rotateX(Math.PI / 2);
  put(rim, 0, 0.7, 0);
  body.add(stamp(rim, 'charcoal', { mode: 'stretch', ao: 'none' }));
  return asset('bin', 'prop', [body], {});
}

export function mailbox() {
  const body = new Node('body', 'paint');
  body.cyl(0.04, 0.05, 1.05, 0, 0.52, 0, 'woodDark', { seg: 6, ao: 'ground' });
  body.solid(0.38, 0.28, 0.55, 0, 1.15, 0, 'truckBlue', { seg: 2, r: 0.06, ao: 'none' });
  body.solid(0.4, 0.06, 0.58, 0, 1.32, 0, 'navy', { seg: 1, r: 0.02, ao: 'none' });
  body.solid(0.16, 0.1, 0.04, 0, 1.16, 0.3, 'silver', { sharp: true, ao: 'none' });
  return asset('mailbox', 'prop', [body], {});
}

export function planter() {
  const body = new Node('body', 'paint');
  body.cyl(0.28, 0.22, 0.32, 0, 0.2, 0, 'stone', { seg: 12, ao: 'ground', mode: 'stretch' });
  body.cyl(0.3, 0.3, 0.06, 0, 0.38, 0, 'stone', { seg: 12, ao: 'none' });
  body.cyl(0.24, 0.24, 0.06, 0, 0.36, 0, 'soil', { seg: 10, ao: 'none' });
  body.sph(0.16, 0, 0.52, 0, 'foliage', { seg: 8, segh: 6, ao: 'none', mode: 'stretch' });
  body.sph(0.1, 0.1, 0.58, 0.05, 'flower', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  body.sph(0.08, -0.1, 0.55, -0.04, 'mustard', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  body.sph(0.09, 0.02, 0.6, -0.08, 'coral', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  return asset('planter', 'prop', [body], {});
}

export function allProps() {
  return [tree('tree', 1), tree('tree_tall', 1.25), hedge(), bench(), hydrant(), lamp(), bin(), mailbox(), planter()];
}
