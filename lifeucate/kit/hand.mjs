/* Cartoon hand with a soft palm, four finger-shaped fingers with a relaxed curl and a thumb. Unit frame = game hand scale s (1.0):
   wrist at y=+0.04, fingers hang toward -y (tips near y=-0.47), palm faces +Z (fingers curl toward +Z), thumb on +X (left hand; mirror with scale.x=-1 for the right). White vertex colour = skin tint. */
import * as THREE from 'three';
import { Builder, sweep, ball, spline } from './sweep.mjs';
const V = (x, y, z) => new THREE.Vector3(x, y, z);
export function hand() {
  const B = new Builder(), shade = (t, a, b) => a + (b - a) * t;
  // palm: soft wedge, wider at the knuckles, flatter than it is wide
  sweep(B, spline([V(0, 0.05, 0), V(0, -0.06, 0.004), V(0, -0.18, 0.008), V(0, -0.225, 0.014)], 8), { n0: V(0, 0, 1), sides: 16, w: (t) => shade(t, 0.092, 0.128) * (t > 0.85 ? 1 - (t - 0.85) * 1.2 : 1), th: (t) => shade(t, 0.066, 0.056) * (t > 0.85 ? 1 - (t - 0.85) * 1.5 : 1), col: (t) => [0.9 + 0.1 * t, 0.9 + 0.1 * t, 0.9 + 0.1 * t], ao: 0.2 });
  // fingers: index, middle, ring, pinky (x from the thumb side outward), staggered lengths, gentle cumulative curl
  const F = [{ x: 0.092, len: 0.205, r: 0.037, curl: 0.34 }, { x: 0.03, len: 0.235, r: 0.039, curl: 0.38 }, { x: -0.032, len: 0.21, r: 0.036, curl: 0.42 }, { x: -0.09, len: 0.16, r: 0.032, curl: 0.5 }];
  F.forEach((f, k) => {
    const pts = [V(f.x, -0.2, 0.008)]; let a = 0.1, p = pts[0].clone(); const segs = 3;
    for (let i = 0; i < segs; i++) { a += f.curl * (0.55 + 0.35 * i); p = p.clone().add(V(-f.x * 0.012, -Math.cos(a) * f.len / segs, Math.sin(a) * f.len / segs)); pts.push(p); }
    sweep(B, spline(pts, 9), { n0: V(1, 0, 0), sides: 8, w: (t) => f.r * (1 - 0.22 * t), th: (t) => f.r * (1 - 0.2 * t) * 0.95, col: (t) => [1 - 0.08 * t, 1 - 0.08 * t, 1 - 0.08 * t], ao: 0.12 });
    ball(B, V(f.x, -0.2, 0.0), [f.r * 1.08, f.r * 1.0, f.r * 1.0], { nu: 8, nv: 5 });
  });
  // thumb: from the base of the palm out and forward, two soft knuckles
  const t0 = V(0.098, -0.07, 0.012), th = [t0, V(0.138, -0.125, 0.034), V(0.158, -0.19, 0.062), V(0.158, -0.245, 0.09)];
  sweep(B, spline(th, 9), { n0: V(0, 0, 1), sides: 8, w: (t) => shade(t, 0.052, 0.04), th: (t) => shade(t, 0.05, 0.038), col: (t) => [1, 1, 1], ao: 0.12 });
  return B;
}
