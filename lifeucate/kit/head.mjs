/* Shared head shape (same as the approved character kit): unit head radius 1.0 at the head origin. */
import * as THREE from 'three';
export const D2R = Math.PI / 180;
export function headPoint(dir, R = 1) {
  let x = dir.x, y = dir.y, z = dir.z;
  const down = Math.max(0, -y), jaw = Math.pow(down, 1.35);
  x *= 1 - 0.2 * jaw; z *= 1 - 0.1 * jaw; y *= 0.97;
  const cheek = Math.exp(-Math.pow((y + 0.18) / 0.3, 2)) * 0.035; x *= 1 + cheek;
  return new THREE.Vector3(x * R * 0.99, y * R, z * R);
}
export function dirAE(azDeg, elDeg) { const az = azDeg * D2R, el = elDeg * D2R; return new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)); }
export function surfacePoint(azDeg, elDeg, R = 1, push = 0) { const dir = dirAE(azDeg, elDeg), p = headPoint(dir, R); return { pos: p.addScaledVector(dir, push), normal: dir.clone() }; }
export function rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
