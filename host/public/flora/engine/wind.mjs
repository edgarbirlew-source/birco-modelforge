// ModelForge flora wind + contact (section 24). Shared vertex convention (glTF custom attributes, FLOAT VEC4, metres, Y up):
//   _WIND_A = branch pivot xyz, w = branch phase 0..1
//   _WIND_B = leaf/blade/petal pivot xyz, w = leaf phase 0..1 (-1 on wood: no flutter)
//   _WIND_C = x level (0 trunk, 1 limb/blade, 2 twig, 3 leaf/flower), y stiffness 0..1, z trunk bend weight, w mass hint
// Motion = three rigid rotations in order: leaf about B, branch about A, plant about the root (angle grows with z^2).
// Rotations keep every leaf and branch the same length (no rubber stretching), and because a limb uses the trunk weight of
// the point where it leaves the trunk, the limb and the trunk at the joint get the same rotation, so joints never open.
// deform() (CPU, used by tests and exports) and WIND_GLSL (GPU, used by the Plant Lab) are the same maths.

// Beaufort-based levels (speeds: Beaufort scale, WMO). Sway angles are modelling choices, tuned by eye.
export const WIND_LEVELS = {
  calm:     { label: 'Calm', beaufort: 0, speed_ms: [0, 0.5], trunk_deg: 0, branch_deg: 0.3, leaf_deg: 3, gust: 0, freq: 0.3, falling: 0 },
  breeze:   { label: 'Gentle breeze', beaufort: 3, speed_ms: [3.4, 5.4], trunk_deg: 0.5, branch_deg: 2, leaf_deg: 10, gust: 0.25, freq: 0.45, falling: 0.3 },
  moderate: { label: 'Moderate wind', beaufort: 4, speed_ms: [5.5, 7.9], trunk_deg: 1.2, branch_deg: 4.5, leaf_deg: 16, gust: 0.4, freq: 0.6, falling: 0.6 },
  strong:   { label: 'Strong wind', beaufort: 6, speed_ms: [10.8, 13.8], trunk_deg: 3, branch_deg: 9, leaf_deg: 26, gust: 0.6, freq: 0.8, falling: 1.2 },
  storm:    { label: 'Storm', beaufort: 9, speed_ms: [20.8, 24.4], trunk_deg: 7, branch_deg: 16, leaf_deg: 38, gust: 0.9, freq: 1.05, falling: 2.5 }
};
const D2R = Math.PI / 180;

// smooth pseudo-gust in 0..1 (sum of sines, no randomness so CPU and GPU agree)
export function gust(t, x, z) { return 0.5 + 0.5 * (0.55 * Math.sin(t * 0.73 + x * 0.05) + 0.3 * Math.sin(t * 1.91 + z * 0.07 + 1.3) + 0.15 * Math.sin(t * 3.7 + 2.1)); }

function rot(px, py, pz, cx, cy, cz, kx, ky, kz, a, o) {
  const c = Math.cos(a), s = Math.sin(a); const x = px - cx, y = py - cy, z = pz - cz;
  const d = kx * x + ky * y + kz * z; const qx = ky * z - kz * y, qy = kz * x - kx * z, qz = kx * y - ky * x;
  o[0] = cx + x * c + qx * s + kx * d * (1 - c); o[1] = cy + y * c + qy * s + ky * d * (1 - c); o[2] = cz + z * c + qz * s + kz * d * (1 - c);
}

// w: { level|levelDef, t, dirDeg, origin:[x,z] (plant world position, for gust phase), contacts:[{x,z,r,push}] in plant-local coords }
export function windAngles(w) {
  const L = typeof w.level === 'string' ? WIND_LEVELS[w.level] : (w.level || WIND_LEVELS.breeze);
  const g = gust(w.t, (w.origin || [0, 0])[0], (w.origin || [0, 0])[1]);
  const a = (w.dirDeg || 0) * D2R; const dir = [Math.cos(a), 0, Math.sin(a)];
  return { L, g, dir, axis: [dir[2], 0, -dir[0]] /* cross(up, dir) */ };
}

// arc-length-preserving bent axis: point at rest height y for tilt phi(u) = T*(u/H)^2 (series, exact enough for T < 0.3 rad)
export function bendAxis(T, H, y) { const a = T / (H * H); const y3 = y * y * y; return [a * y3 / 3 - a * a * a * y3 * y3 * y / 42, y - a * a * y3 * y * y / 10 + a * a * a * a * y3 * y3 * y3 / 216]; }
// w.height = plant height in metres (needed for the trunk bend; stored in GLB extras as flora.height_m)
// out positions (Float32Array) from rest positions; returns out. Normals: pass nOut to rotate them too.
export function deform(part, w, out, nOut) {
  const { L, g, axis, dir } = windAngles(w); const t = w.t; const Hh = w.height || 10; const P = part.positions, A = part.windA, B = part.windB, C = part.windC, N = part.normals;
  out = out || new Float32Array(P.length); const o = [0, 0, 0], on = [0, 0, 0]; const contacts = w.contacts || [];
  const gustF = 1 - L.gust + L.gust * g; const trunkA = L.trunk_deg * D2R * (0.65 + 0.35 * Math.sin(t * L.freq * 1.3)) * gustF;
  for (let v = 0, i = 0, j = 0; v < P.length / 3; v++, i += 3, j += 4) {
    let x = P[i], y = P[i + 1], z = P[i + 2]; let nx = N ? N[i] : 0, ny = N ? N[i + 1] : 1, nz = N ? N[i + 2] : 0;
    const level = C[j], stiff = C[j + 1], zw = C[j + 2], mass = C[j + 3]; const free = 1 - stiff;
    // 1. leaf flutter about its own pivot (axis mixes wind axis and a phase-dependent axis)
    if (B[j + 3] >= 0 && L.leaf_deg > 0) {
      const ph = B[j + 3] * 6.283; const ang = L.leaf_deg * D2R * free * Math.sin(t * (2.2 + 2.5 * L.freq) + ph * 3) * (0.5 + 0.5 * gustF);
      let kx = axis[0] + 0.6 * Math.sin(ph), ky = 0.5 * Math.cos(ph), kz = axis[2] + 0.6 * Math.cos(ph * 1.7); const kl = Math.hypot(kx, ky, kz) || 1; kx /= kl; ky /= kl; kz /= kl;
      rot(x, y, z, B[j], B[j + 1], B[j + 2], kx, ky, kz, ang, o); x = o[0]; y = o[1]; z = o[2];
      if (N) { rot(nx, ny, nz, 0, 0, 0, kx, ky, kz, ang, on); nx = on[0]; ny = on[1]; nz = on[2]; }
    }
    // 2. branch / blade sway about its pivot: steady downwind bend + oscillation (+ contact push)
    if (level >= 1) {
      const ph = A[j + 3] * 6.283; let ang = L.branch_deg * D2R * free * (0.55 * gustF + 0.45 * Math.sin(t * L.freq * 2.1 + ph)) * (1 + mass * 0.6);
      let kx = axis[0], ky = 0, kz = axis[2];
      for (const c of contacts) { // bend away from a body walking through (grass, shrubs, low branches)
        const dx = A[j] - c.x, dz = A[j + 2] - c.z; const d = Math.hypot(dx, dz); if (d > c.r) continue;
        const f = (1 - d / c.r) * (c.push ?? 1); const bend = 70 * D2R * f * free; const ux = d > 1e-4 ? dx / d : 1, uz = d > 1e-4 ? dz / d : 0;
        // combine as a single rotation: axis = cross(up, away)
        const tx = kx * ang + uz * bend, tz = kz * ang - ux * bend; ang = Math.hypot(tx, tz); if (ang > 1e-6) { kx = tx / ang; kz = tz / ang; }
      }
      if (ang !== 0) { rot(x, y, z, A[j], A[j + 1], A[j + 2], kx, ky, kz, ang, o); x = o[0]; y = o[1]; z = o[2]; if (N) { rot(nx, ny, nz, 0, 0, 0, kx, ky, kz, ang, on); nx = on[0]; ny = on[1]; nz = on[2]; } }
    }
    // 3. whole-plant bend: the trunk axis bends along an arc of constant length (tilt phi(u) = Theta*(u/H)^2), and each
    //    vertex rides rigidly with the axis point at its attach height ya = zw*H (trunk vertices: their own height)
    if (trunkA > 0 && zw > 0 && stiff < 1.0001) {
      const ya = zw * Hh; const phi = trunkA * zw * zw; const [sx, sy] = bendAxis(trunkA, Hh, ya);
      rot(x, y, z, 0, ya, 0, axis[0], 0, axis[2], phi, o);
      x = o[0] + dir[0] * sx; y = o[1] - ya + sy; z = o[2] + dir[2] * sx;
      if (N) { rot(nx, ny, nz, 0, 0, 0, axis[0], 0, axis[2], phi, on); nx = on[0]; ny = on[1]; nz = on[2]; }
    }
    out[i] = x; out[i + 1] = y; out[i + 2] = z; if (nOut) { nOut[i] = nx; nOut[i + 1] = ny; nOut[i + 2] = nz; }
  }
  return out;
}

// GLSL for three.js onBeforeCompile (attributes windA/windB/windC; uniforms below). Same maths as deform().
export const WIND_GLSL = {
  header: `
attribute vec4 windA; attribute vec4 windB; attribute vec4 windC;
uniform float uT; uniform vec4 uLevel; /* trunk_deg, branch_deg, leaf_deg, freq */ uniform float uGust; uniform vec2 uDir; uniform vec2 uOrigin; uniform float uHeight;
uniform vec4 uContact[4]; /* x, z, r, push (plant-local) */
// Range reduction and a Taylor polynomial keep the shader's trigonometry accurate on software WebGL.
float mfSin(float x) {
  const float pi = 3.141592653589793;
  const float tau = 6.283185307179586;
  x -= tau * floor(x / tau + 0.5);
  if (x > 0.5 * pi) x = pi - x;
  else if (x < -0.5 * pi) x = -pi - x;
  float x2 = x * x;
  return x * (1.0 + x2 * (-1.0/6.0 + x2 * (1.0/120.0 + x2 * (-1.0/5040.0 + x2 * (1.0/362880.0 - x2/39916800.0)))));
}
float mfCos(float x) { return mfSin(x + 1.570796326794897); }
vec3 mfRot(vec3 p, vec3 c, vec3 k, float a){ vec3 q=p-c; float co=mfCos(a), si=mfSin(a); return c + q*co + cross(k,q)*si + k*dot(k,q)*(1.0-co); }
float mfGust(float t, float x, float z){ return 0.5+0.5*(0.55*mfSin(t*0.73+x*0.05)+0.3*mfSin(t*1.91+z*0.07+1.3)+0.15*mfSin(t*3.7+2.1)); }
void mfWind(inout vec3 p, inout vec3 n){
  float D=0.0174533; vec3 ax=vec3(uDir.y,0.0,-uDir.x); float g=mfGust(uT,uOrigin.x,uOrigin.y); float gf=1.0-uGust+uGust*g;
  float stiff=windC.y, fr=1.0-stiff;
  if(windB.w>=0.0 && uLevel.z>0.0){ float ph=windB.w*6.283; float a=uLevel.z*D*fr*mfSin(uT*(2.2+2.5*uLevel.w)+ph*3.0)*(0.5+0.5*gf);
    vec3 k=normalize(vec3(ax.x+0.6*mfSin(ph),0.5*mfCos(ph),ax.z+0.6*mfCos(ph*1.7))); p=mfRot(p,windB.xyz,k,a); n=mfRot(n,vec3(0.0),k,a); }
  if(windC.x>=1.0){ float ph=windA.w*6.283; float a=uLevel.y*D*fr*(0.55*gf+0.45*mfSin(uT*uLevel.w*2.1+ph))*(1.0+windC.w*0.6);
    vec2 t2=vec2(ax.x,ax.z)*a;
    for(int i=0;i<4;i++){ vec4 c=uContact[i]; if(c.z<=0.0) continue; vec2 dd=windA.xz-c.xy; float d=length(dd); if(d>c.z) continue;
      float f=(1.0-d/c.z)*c.w; float b=70.0*D*f*fr; vec2 u=d>1e-4?dd/d:vec2(1.0,0.0); t2+=vec2(u.y,-u.x)*b; }
    a=length(t2); if(a>1e-6){ vec3 k=vec3(t2.x/a,0.0,t2.y/a); p=mfRot(p,windA.xyz,k,a); n=mfRot(n,vec3(0.0),k,a); } }
  float ta=uLevel.x*D*(0.65+0.35*mfSin(uT*uLevel.w*1.3))*gf;
  if(ta>0.0 && windC.z>0.0 && stiff<1.0001){ float ya=windC.z*uHeight; float phi=ta*windC.z*windC.z; float aa=ta/(uHeight*uHeight); float y3=ya*ya*ya;
    float sx=aa*y3/3.0-aa*aa*aa*y3*y3*ya/42.0; float sy=ya-aa*aa*y3*ya*ya/10.0+aa*aa*aa*aa*y3*y3*y3/216.0;
    vec3 q=mfRot(p,vec3(0.0,ya,0.0),ax,phi); p=vec3(q.x+uDir.x*sx, q.y-ya+sy, q.z+uDir.y*sx); n=mfRot(n,vec3(0.0),ax,phi); }
}
`,
  begin: 'vec3 transformed = vec3( position ); vec3 mfN = objectNormal; mfWind(transformed, mfN);',
  normal: `vec3 objectNormal = vec3( normal ); { vec3 _p = position; mfWind(_p, objectNormal); }
#ifdef USE_TANGENT
vec3 objectTangent = vec3( tangent.xyz );
{ vec3 _p = position; mfWind(_p, objectTangent); }
#endif`
};

// Falling leaves / petals: deterministic particle paths from canopy points (section 24). Each particle: spawn time,
// start point, colour index; position(t) drifts downwind with flutter and lands on the ground (y = 0) and stays.
export function fallingParticles(points, level, count, seed = 1) {
  const L = typeof level === 'string' ? WIND_LEVELS[level] : level; let s = seed >>> 0 || 1;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  const out = []; if (!points.length) return out;
  for (let i = 0; i < count; i++) { const p = points[Math.floor(rnd() * points.length)]; out.push({ p0: p, t0: rnd() * 20, fall: 0.6 + rnd() * 0.6, drift: (0.4 + rnd()) * (L.speed_ms[0] * 0.25 + 0.3), phase: rnd() * 6.28 }); }
  return out;
}
export function particleAt(q, t, dirDeg) {
  const a = dirDeg * D2R; const age = ((t - q.t0) % 20 + 20) % 20; const h = q.p0[1] - q.fall * age; const landed = h <= 0.01;
  const tt = landed ? q.p0[1] / q.fall : age; const fl = Math.sin(tt * 3 + q.phase) * 0.25;
  return [q.p0[0] + Math.cos(a) * q.drift * tt + fl, landed ? 0.01 : h, q.p0[2] + Math.sin(a) * q.drift * tt + Math.cos(tt * 2.3 + q.phase) * 0.25];
}

// One shared wind setting for plants AND weather effects (fx lane, host/public/fx/). Mutate it with setWind(); every
// consumer reads the same object each frame. dir = unit [x, z] (direction the wind blows TOWARD), speed m/s, gust 0..1.
export const sharedWind = { dir: [Math.cos(30 * D2R), Math.sin(30 * D2R)], speed: 4.4, gust: 0.25, level: 'breeze' };
export function levelFromSpeed(ms) { let best = 'calm'; for (const [k, L] of Object.entries(WIND_LEVELS)) if (ms >= L.speed_ms[0] * 0.9) best = k; return best; }
export function setWind(w = {}) {
  if (w.level && WIND_LEVELS[w.level]) { const L = WIND_LEVELS[w.level]; sharedWind.level = w.level; sharedWind.speed = (L.speed_ms[0] + L.speed_ms[1]) / 2; sharedWind.gust = L.gust; }
  if (w.speed != null) { sharedWind.speed = w.speed; sharedWind.level = levelFromSpeed(w.speed); if (w.gust == null) sharedWind.gust = WIND_LEVELS[sharedWind.level].gust; }
  if (w.gust != null) sharedWind.gust = w.gust;
  if (w.dirDeg != null) sharedWind.dir = [Math.cos(w.dirDeg * D2R), Math.sin(w.dirDeg * D2R)];
  if (w.dir) { const l = Math.hypot(w.dir[0], w.dir[1]) || 1; sharedWind.dir = [w.dir[0] / l, w.dir[1] / l]; }
  return sharedWind;
}
