/* Invented town vehicles. No real grilles, badges or lettering.
   Origin: ground at the wheelbase centre. +Z forward, +X is the vehicle's left.
   Sizes are the Lifeucate spec (length x width x height, metres). */
import * as THREE from 'three';
import { Node, stamp, put, loftTube } from './mesh.mjs';

const JOB = 'MF-UCATE-20261213-VEH';
const SOFT = { ao: 'soft', mode: 'stretch' };

function wheelNode(name, x, y, z, r, width) {
  const n = new Node(name, 'paint');
  const add = (g, tile) => n.add(stamp(g, tile, { mode: 'stretch', ao: 'none' }));
  const tire = new THREE.TorusGeometry(r * 0.74, r * 0.26, 7, 18);
  tire.rotateY(Math.PI / 2);
  add(tire, 'rubber');
  const drum = new THREE.CylinderGeometry(r * 0.72, r * 0.72, width * 0.62, 14);
  drum.rotateZ(Math.PI / 2);
  add(drum, 'rubber');
  const rim = new THREE.CylinderGeometry(r * 0.5, r * 0.5, width * 0.7, 14);
  rim.rotateZ(Math.PI / 2);
  add(rim, 'steel');
  const hub = new THREE.CylinderGeometry(r * 0.16, r * 0.16, width * 0.78, 10);
  hub.rotateZ(Math.PI / 2);
  add(hub, 'steel');
  for (let k = 0; k < 3; k++) {
    const a = (k / 3) * Math.PI * 2;
    const slot = new THREE.BoxGeometry(width * 0.16, r * 0.09, r * 0.28);
    slot.translate(Math.sign(x || 1) * width * 0.32, Math.cos(a) * r * 0.32, Math.sin(a) * r * 0.32);
    add(slot, 'charcoal');
  }
  n.translation = [x, y, z];
  return n;
}

function lamps(x, yFront, zFront, yRear, zRear, s = 0.11) {
  const mk = (name, px, py, pz, tile, sy) => {
    const n = new Node(name, 'lamp');
    n.sph(1, 0, 0, 0, tile, { scale: [s, sy || s, s * 0.55], mode: 'stretch', ao: 'none', seg: 10, segh: 8 });
    n.translation = [px, py, pz];
    return n;
  };
  return [
    mk('lamp_front_l', x, yFront, zFront, 'lamp'),
    mk('lamp_front_r', -x, yFront, zFront, 'lamp'),
    mk('lamp_rear_l', x * 0.9, yRear, zRear, 'lampRed', s * 0.7),
    mk('lamp_rear_r', -x * 0.9, yRear, zRear, 'lampRed', s * 0.7),
  ];
}

function wheels(x, zf, zr, r, w) {
  return [
    wheelNode('wheel_fl', x, r, zf, r, w),
    wheelNode('wheel_fr', -x, r, zf, r, w),
    wheelNode('wheel_rl', x, r, zr, r, w),
    wheelNode('wheel_rr', -x, r, zr, r, w),
  ];
}

function arches(body, x, zf, zr, r) {
  [x, -x].forEach((px) => [zf, zr].forEach((z) => {
    const g = new THREE.TorusGeometry(r * 1.08, r * 0.2, 5, 12, Math.PI);
    g.rotateY(Math.PI / 2);
    put(g, px, r, z);
    body.add(stamp(g, 'charcoal', { mode: 'stretch', ao: 'none' }));
    body.cyl(r * 0.92, r * 0.92, 0.04, px - Math.sign(px) * 0.06, r, z, 'charcoal', { axis: 'x', seg: 12, ao: 'none', mode: 'stretch' });
  }));
}

function bezels(body, x, y, z, r) {
  [-1, 1].forEach((s) => {
    const g = new THREE.TorusGeometry(r, r * 0.28, 6, 12);
    put(g, s * x, y, z);
    body.add(stamp(g, 'steel', { mode: 'stretch', ao: 'none' }));
  });
}

function cabGlass(glass, w, y, z0, z1, h) {
  glass.solid(w, h, 0.03, 0, y, z0, 'white', { ...SOFT, rot: [-0.42, 0, 0], sharp: true });
  glass.solid(0.03, h * 0.85, (z1 - z0) * 0.7, w / 2, y - 0.02, (z0 + z1) / 2 - 0.05, 'white', { ...SOFT, sharp: true });
  glass.solid(0.03, h * 0.85, (z1 - z0) * 0.7, -w / 2, y - 0.02, (z0 + z1) / 2 - 0.05, 'white', { ...SOFT, sharp: true });
  glass.solid(w * 0.85, h * 0.55, 0.03, 0, y, z1, 'white', { ...SOFT, rot: [0.3, 0, 0], sharp: true });
}

function seats(body, y, z) {
  [-0.38, 0.38].forEach((x) => {
    body.solid(0.42, 0.1, 0.42, x, y, z, 'charcoal', { seg: 1, r: 0.04, ao: 'none' });
    body.solid(0.42, 0.4, 0.1, x, y + 0.24, z - 0.16, 'navy', { seg: 1, r: 0.04, ao: 'none' });
  });
  const wheel = new THREE.TorusGeometry(0.16, 0.02, 6, 14);
  wheel.rotateX(-0.5);
  put(wheel, -0.38, y + 0.28, z + 0.38);
  body.add(stamp(wheel, 'charcoal', { mode: 'stretch', ao: 'none' }));
  body.solid(0.9, 0.12, 0.28, 0, y + 0.16, z + 0.42, 'charcoal', { sharp: true, ao: 'none' });
}

function asset(id, nodes, extras) {
  return { id, job: JOB, kind: id === 'bike' ? 'bike' : 'vehicle', nodes, extras: Object.assign({ job: JOB, atlas: 'town-atlas-v1' }, extras) };
}

export function pickup() {
  const body = new Node('body', 'paint'), glass = new Node('glass', 'glass');
  const r = 0.34, xw = 0.82, zf = 1.52, zr = -1.52;
  body.solid(1.82, 0.34, 4.85, 0, 0.58, 0, 'silver', { seg: 1, r: 0.06, ...SOFT });
  body.solid(1.74, 0.36, 2.15, 0, 0.95, 1.15, 'truckBlue', { seg: 1, r: 0.08, ...SOFT });
  body.solid(1.7, 0.16, 1.7, 0, 1.16, 1.2, 'truckBlue', { seg: 2, r: 0.06, ...SOFT });
  body.solid(1.66, 0.58, 1.65, 0, 1.4, -0.2, 'truckBlue', { seg: 2, r: 0.12, ...SOFT });
  body.solid(1.5, 0.08, 1.4, 0, 1.72, -0.22, 'truckBlue', { seg: 1, r: 0.04, ...SOFT });
  body.solid(1.5, 0.08, 1.85, 0, 0.96, -1.65, 'charcoal', { sharp: true, ao: 'soft' });
  [-0.78, 0.78].forEach((x) => body.solid(0.08, 0.32, 1.8, x, 1.16, -1.62, 'truckBlue', { seg: 1, r: 0.03, ...SOFT }));
  body.solid(1.52, 0.34, 0.08, 0, 1.14, -2.48, 'truckBlue', { seg: 1, r: 0.03, ...SOFT });
  body.solid(1.52, 0.36, 0.08, 0, 1.16, -0.95, 'truckBlue', { seg: 1, r: 0.03, ...SOFT });
  body.solid(1.9, 0.2, 0.18, 0, 0.5, 2.42, 'steel', { seg: 1, r: 0.05, ao: 'soft' });
  body.solid(1.9, 0.18, 0.16, 0, 0.48, -2.46, 'steel', { seg: 1, r: 0.04, ao: 'soft' });
  body.solid(0.7, 0.1, 0.06, 0, 0.78, 2.46, 'charcoal', { sharp: true, ao: 'none' });
  [-1, 1].forEach((s) => {
    body.solid(0.04, 0.08, 0.16, s * 0.86, 1.15, 0.15, 'steel', { sharp: true, ao: 'none' });
    body.solid(0.08, 0.1, 0.16, s * 0.9, 1.55, 0.35, 'truckBlue', { seg: 1, r: 0.02, ao: 'none' });
    body.solid(0.14, 0.08, 0.08, s * 0.98, 1.52, 0.42, 'charcoal', { sharp: true, ao: 'none' });
  });
  arches(body, xw, zf, zr, r);
  bezels(body, 0.62, 0.95, 2.5, 0.12);
  cabGlass(glass, 1.35, 1.42, 0.62, -0.95, 0.46);
  seats(body, 1.08, -0.15);
  const nodes = [body, glass, ...wheels(xw, zf, zr, r, 0.2), ...lamps(0.62, 0.95, 2.55, 0.95, -2.52, 0.1)];
  return asset('pickup', nodes, { size: [5.2, 2.0, 1.8] });
}

export function hatchback() {
  const body = new Node('body', 'paint'), glass = new Node('glass', 'glass');
  const r = 0.3, xw = 0.72, zf = 1.15, zr = -1.15;
  body.solid(1.64, 0.42, 3.55, 0, 0.62, 0.05, 'coral', { seg: 2, r: 0.12, ...SOFT });
  body.solid(1.52, 0.58, 2.15, 0, 1.16, -0.25, 'coral', { seg: 2, r: 0.12, ...SOFT });
  body.solid(1.36, 0.1, 1.7, 0, 1.46, -0.35, 'cream', { seg: 2, r: 0.05, ...SOFT });
  body.solid(1.68, 0.16, 0.2, 0, 0.42, 1.82, 'charcoal', { seg: 1, r: 0.05, ao: 'soft' });
  body.solid(1.68, 0.16, 0.2, 0, 0.42, -1.78, 'charcoal', { seg: 1, r: 0.05, ao: 'soft' });
  body.solid(0.9, 0.08, 0.05, 0, 0.72, 1.9, 'charcoal', { sharp: true, ao: 'none' });
  [-1, 1].forEach((s) => {
    body.solid(0.04, 0.06, 0.14, s * 0.86, 0.95, 0.15, 'white', { sharp: true, ao: 'none' });
    body.solid(0.08, 0.08, 0.12, s * 0.84, 1.22, 0.7, 'coral', { seg: 1, r: 0.02, ao: 'none' });
  });
  arches(body, xw, zf, zr, r);
  bezels(body, 0.55, 0.72, 1.9, 0.09);
  cabGlass(glass, 1.25, 1.05, 0.85, -1.15, 0.38);
  seats(body, 0.78, -0.2);
  const nodes = [body, glass, ...wheels(xw, zf, zr, r, 0.18), ...lamps(0.55, 0.72, 1.95, 0.78, -1.88, 0.08)];
  return asset('hatchback', nodes, { size: [4.0, 1.8, 1.5] });
}

export function van() {
  const body = new Node('body', 'paint'), glass = new Node('glass', 'glass');
  const r = 0.36, xw = 0.8, zf = 1.55, zr = -1.5;
  body.solid(1.86, 1.55, 4.7, 0, 1.32, -0.1, 'teal', { seg: 2, r: 0.14, ...SOFT });
  body.solid(1.88, 0.14, 4.55, 0, 0.72, -0.05, 'cream', { seg: 1, r: 0.04, ...SOFT });
  body.solid(1.6, 0.1, 2.6, 0, 2.12, -0.35, 'cream', { seg: 1, r: 0.04, ...SOFT });
  body.solid(1.96, 0.18, 0.22, 0, 0.48, 2.4, 'steel', { seg: 2, r: 0.06, ao: 'soft' });
  body.solid(1.96, 0.18, 0.2, 0, 0.48, -2.45, 'steel', { seg: 2, r: 0.06, ao: 'soft' });
  [-1, 1].forEach((s) => {
    body.solid(0.05, 0.08, 0.16, s * 0.98, 1.15, 0.4, 'steel', { sharp: true, ao: 'none' });
    body.solid(0.1, 0.1, 0.14, s * 0.94, 1.55, 1.35, 'teal', { seg: 1, r: 0.03, ao: 'none' });
  });
  arches(body, xw, zf, zr, r);
  bezels(body, 0.62, 0.85, 2.48, 0.1);
  glass.solid(1.4, 0.62, 0.04, 0, 1.62, 2.15, 'white', { ...SOFT, rot: [-0.25, 0, 0], sharp: true });
  glass.solid(0.03, 0.55, 0.9, 0.92, 1.65, 1.15, 'white', { sharp: true, ao: 'none' });
  glass.solid(0.03, 0.55, 0.9, -0.92, 1.65, 1.15, 'white', { sharp: true, ao: 'none' });
  glass.solid(0.03, 0.5, 0.7, 0.92, 1.62, -0.35, 'white', { sharp: true, ao: 'none' });
  glass.solid(0.03, 0.5, 0.7, -0.92, 1.62, -0.35, 'white', { sharp: true, ao: 'none' });
  seats(body, 0.95, 0.85);
  const nodes = [body, glass, ...wheels(xw, zf, zr, r, 0.2), ...lamps(0.62, 0.85, 2.52, 0.9, -2.5, 0.1)];
  return asset('van', nodes, { size: [5.2, 2.0, 2.2] });
}

export function bus() {
  const body = new Node('body', 'paint'), glass = new Node('glass', 'glass');
  const r = 0.46, xw = 1.02, zf = 2.85, zr = -2.85;
  body.solid(2.35, 2.2, 8.9, 0, 1.78, 0, 'mustard', { seg: 2, r: 0.16, ...SOFT });
  body.solid(2.4, 0.28, 9.05, 0, 0.7, 0, 'charcoal', { seg: 1, r: 0.06, ...SOFT });
  body.solid(2.2, 0.1, 8.2, 0, 2.35, 0, 'cream', { seg: 1, r: 0.04, ao: 'none' });
  body.solid(2.1, 0.12, 7.6, 0, 2.92, -0.1, 'mustard', { seg: 1, r: 0.04, ...SOFT });
  body.solid(2.45, 0.2, 0.28, 0, 0.5, 4.6, 'charcoal', { seg: 1, r: 0.06, ao: 'soft' });
  body.solid(2.45, 0.2, 0.26, 0, 0.5, -4.58, 'charcoal', { seg: 1, r: 0.06, ao: 'soft' });
  for (let i = 0; i < 5; i++) {
    const z = -3.1 + i * 1.25;
    glass.solid(0.04, 0.78, 0.95, 1.16, 2.05, z, 'white', { sharp: true, ao: 'none' });
    glass.solid(0.04, 0.78, 0.95, -1.16, 2.05, z, 'white', { sharp: true, ao: 'none' });
    [-1.16, 1.16].forEach((x) => {
      body.solid(0.05, 0.06, 1.02, x, 2.48, z, 'cream', { sharp: true, ao: 'none' });
      body.solid(0.05, 0.06, 1.02, x, 1.64, z, 'cream', { sharp: true, ao: 'none' });
    });
  }
  glass.solid(1.7, 0.9, 0.04, 0, 2.1, 4.48, 'white', { sharp: true, ao: 'none' });
  body.solid(0.7, 0.22, 0.06, 0, 2.7, 4.5, 'charcoal', { sharp: true, ao: 'none' });
  for (let i = 0; i < 6; i++) {
    body.solid(0.4, 0.1, 0.4, -0.55 + (i % 2) * 0.7, 1.05, -2.4 + i * 0.85, 'navy', { seg: 1, r: 0.03, ao: 'none' });
  }
  arches(body, xw, zf, zr, r);
  bezels(body, 0.85, 0.95, 4.62, 0.12);
  const nodes = [body, glass, ...wheels(xw, zf, zr, r, 0.24), ...lamps(0.85, 0.95, 4.68, 1.05, -4.65, 0.12)];
  return asset('bus', nodes, { size: [9.5, 2.5, 3.0] });
}

function awning(paint, xInner, y, z0, z1, depth) {
  const n = 8, len = (z1 - z0) / n;
  for (let i = 0; i < n; i++) {
    const z = z0 + (i + 0.5) * len;
    const tile = i % 2 ? 'awningCream' : 'awning';
    paint.solid(depth, 0.045, len * 0.94, xInner + depth / 2, y - depth * 0.22, z, tile, { rot: [0, 0, -0.42], sharp: true, ao: 'none', mode: 'stretch' });
    paint.sph(len * 0.4, xInner + depth * 0.92, y - depth * 0.55, z, tile, { scale: [0.55, 0.7, 1], seg: 7, segh: 5, ao: 'none', mode: 'stretch' });
  }
}

export function foodTruck() {
  const body = new Node('body', 'paint'), glass = new Node('glass', 'glass');
  const r = 0.38, xw = 0.72, zf = 1.55, zr = -1.7;
  // Step van: tall rounded cargo box, lower cab, and a short curved roof dropping into a sloped windshield.
  body.solid(1.9, 0.72, 5.75, 0, 0.86, 0, 'teal', { seg: 1, r: 0.16, ...SOFT });
  body.solid(1.82, 1.28, 3.85, 0, 1.9, -0.9, 'cream', { seg: 1, r: 0.2, ...SOFT });
  body.solid(1.72, 0.72, 1.75, 0, 1.4, 1.85, 'cream', { seg: 1, r: 0.16, ...SOFT });
  loftTube(body, 'cream', [
    { z: 0.7, hw: 0.86, y0: 2.15, y1: 2.55 },
    { z: 1.35, hw: 0.84, y0: 1.85, y1: 2.35 },
    { z: 1.9, hw: 0.8, y0: 1.6, y1: 1.9 },
  ], { samples: 12, power: 4, outY: 2.1, stamp: { mode: 'stretch', ao: 'soft' } });
  glass.solid(1.45, 0.7, 0.04, 0, 1.7, 2.45, 'white', { ...SOFT, rot: [-0.28, 0, 0], sharp: true });
  glass.solid(0.04, 0.48, 0.7, 0.84, 1.55, 1.7, 'white', { sharp: true, ao: 'none' });
  glass.solid(0.04, 0.48, 0.7, -0.84, 1.55, 1.7, 'white', { sharp: true, ao: 'none' });
  body.solid(0.08, 0.7, 0.06, 0, 1.7, 2.05, 'cream', { sharp: true, ao: 'none' });
  body.solid(1.7, 0.16, 0.14, 0, 0.52, 2.86, 'steel', { seg: 1, r: 0.04, ao: 'soft' });
  body.solid(1.7, 0.16, 0.14, 0, 0.5, -2.86, 'steel', { seg: 1, r: 0.04, ao: 'soft' });
  bezels(body, 0.48, 1.05, 2.7, 0.1);
  body.cyl(0.1, 0.1, 0.12, -0.3, 2.62, -0.8, 'steel', { seg: 8, ao: 'none', mode: 'stretch' });
  body.solid(0.28, 0.06, 0.28, 0.15, 2.58, -0.2, 'gold', { seg: 1, r: 0.02, ao: 'none' });
  body.sph(0.1, 0.15, 2.68, -0.2, 'flower', { scale: [1, 0.7, 1], seg: 7, segh: 5, ao: 'none', mode: 'stretch' });
  body.sph(0.04, 0.15, 2.78, -0.2, 'hydrant', { seg: 6, segh: 4, ao: 'none', mode: 'stretch' });
  body.solid(0.32, 0.06, 1.6, 0.98, 1.32, -0.4, 'wood', { seg: 1, r: 0.02, ao: 'none', su: 0.35, sv: 0.18 });
  for (let i = 0; i < 5; i++) {
    const tile = ['gold', 'awning', 'leaf', 'cream', 'coral'][i];
    body.cyl(0.045, 0.04, 0.16, 1.02, 1.44, -0.95 + i * 0.3, tile, { seg: 7, ao: 'none', mode: 'stretch' });
  }
  awning(body, 0.86, 2.05, -1.2, 0.35, 0.34);
  body.solid(0.05, 0.7, 0.5, 0.9, 1.65, -1.45, 'charcoal', { sharp: true, ao: 'none' });
  arches(body, xw, zf, zr, r);
  seats(body, 1.2, 1.15);
  const nodes = [body, glass, ...wheels(xw, zf, zr, r, 0.2), ...lamps(0.48, 1.05, 2.75, 1.0, -2.8, 0.09)];
  return asset('foodTruck', nodes, { size: [6.0, 2.2, 2.9] });
}

export function bike() {
  const body = new Node('body', 'paint');
  const r = 0.34, zf = 0.56, zr = -0.56;
  const tube = (y0, z0, y1, z1, rad, tile) => {
    const g = new THREE.CylinderGeometry(rad, rad, Math.hypot(y1 - y0, z1 - z0), 7);
    const ang = Math.atan2(z1 - z0, y1 - y0);
    g.rotateX(ang);
    put(g, 0, (y0 + y1) / 2, (z0 + z1) / 2);
    body.add(stamp(g, tile, { mode: 'stretch', ao: 'none' }));
  };
  tube(r, zf, 0.98, 0.2, 0.028, 'coral');
  tube(r, zr, 0.74, -0.02, 0.03, 'coral');
  tube(0.74, -0.02, 0.98, 0.2, 0.03, 'coral');
  tube(r + 0.02, zr, r + 0.02, zf - 0.05, 0.025, 'charcoal');
  body.solid(0.12, 0.05, 0.28, 0, 1.0, -0.08, 'navy', { seg: 1, r: 0.02, ao: 'none' });
  body.solid(0.6, 0.04, 0.06, 0, 1.06, 0.5, 'charcoal', { seg: 1, r: 0.015, ao: 'none' });
  body.cyl(0.015, 0.015, 0.22, 0, 0.34, 0.05, 'steel', { axis: 'x', seg: 6, ao: 'none' });
  [-0.16, 0.16].forEach((x) => body.solid(0.08, 0.025, 0.14, x, 0.34, 0.05 + (x > 0 ? 0.1 : -0.1), 'charcoal', { sharp: true, ao: 'none' }));
  const nodes = [body, wheelNode('wheel_fl', 0, r, zf, r, 0.06), wheelNode('wheel_rl', 0, r, zr, r, 0.06)];
  const lamp = new Node('lamp_front_l', 'lamp');
  lamp.sph(0.04, 0, 0.85, 0.5, 'lamp', { seg: 8, segh: 6, ao: 'none', mode: 'stretch' });
  nodes.push(lamp);
  return asset('bike', nodes, { size: [1.8, 0.6, 1.1] });
}

export function allVehicles() {
  return [pickup(), hatchback(), van(), bus(), foodTruck(), bike()];
}
