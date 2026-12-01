// Smoother, more lifelike moves for any rigged model in ModelForge (Edgar 2026-11-30: "I'm still not happy with the avatar
// movements. How do we make it more fluid. More real?"). Runs in the app on every model's own clips, nothing built outside:
//  1) smoothClips: many moves were keyed at 24 fps with straight-line steps between keys, so joints changed speed with a
//     jolt at every key (walk, run, cheer). Each joint is re-sampled at 60 fps along a curve through its keys
//     (Catmull-Rom; looping moves wrap round so the loop point is smooth too). Keys stay where they were.
//  2) createBodyLife: a living body on top of any move: slow breathing in the chest and spine and a slight, slow drift of the
//     head, so a held pose (talk, sit, still) is never frozen. Small enough not to change what the move shows.
export function smoothClips(THREE, clips, fps = 60) {
  return clips.map(clip => {
    const tracks = clip.tracks.map(tr => tr.clone());
    const rot = tracks.filter(t => t instanceof THREE.QuaternionKeyframeTrack && t.times.length > 2);
    const near = t => { const v = t.values, n = v.length / 4, a = 0, b = (n - 1) * 4; return Math.abs(Math.abs(v[a] * v[b] + v[a + 1] * v[b + 1] + v[a + 2] * v[b + 2] + v[a + 3] * v[b + 3]) - 1) < 2e-4; };
    const loop = rot.length > 0 && rot.every(near);
    const out = tracks.map(tr => {
      const isQ = tr instanceof THREE.QuaternionKeyframeTrack, isV = tr instanceof THREE.VectorKeyframeTrack;
      if (!(isQ || isV) || tr.times.length < 3 || tr.getInterpolation() === THREE.InterpolateDiscrete) return tr;
      const T = tr.times, d = tr.getValueSize(), n = T.length, V = Float32Array.from(tr.values);
      if (isQ) for (let k = 1; k < n; k++) { let dot = 0; for (let c = 0; c < 4; c++) dot += V[k * 4 + c] * V[(k - 1) * 4 + c]; if (dot < 0) for (let c = 0; c < 4; c++) V[k * 4 + c] *= -1; }
      const m = loop ? n - 1 : n;   // a looping move repeats its first key at the end
      const key = (k, c) => { if (loop) k = ((k % m) + m) % m; else k = Math.max(0, Math.min(n - 1, k)); return V[k * d + c]; };
      const t0 = T[0], t1 = T[n - 1], steps = Math.max(2, Math.round((t1 - t0) * fps)), times = new Float32Array(steps + 1), vals = new Float32Array((steps + 1) * d);
      let s = 0;
      for (let i = 0; i <= steps; i++) {
        const t = t0 + (t1 - t0) * i / steps; times[i] = t;
        while (s < n - 2 && T[s + 1] < t) s++;
        const u = Math.min(1, Math.max(0, (t - T[s]) / Math.max(T[s + 1] - T[s], 1e-6))), u2 = u * u, u3 = u2 * u;
        let len = 0;
        for (let c = 0; c < d; c++) {
          let p0 = key(s - 1, c), p1 = key(s, c), p2 = key(s + 1, c), p3 = key(s + 2, c);
          if (isQ && loop) { const sg = (a, b) => { let dot = 0; for (let q = 0; q < 4; q++) dot += key(a, q) * key(b, q); return dot < 0 ? -1 : 1; }; p0 *= sg(s - 1, s); p3 *= sg(s + 2, s); p2 *= sg(s + 1, s); }
          const v = 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3);
          vals[i * d + c] = v; len += v * v;
        }
        if (isQ) { len = Math.sqrt(len) || 1; for (let c = 0; c < 4; c++) vals[i * 4 + c] /= len; }
      }
      for (let pass = 0; pass < 2; pass++) {   // a light [1,2,1] pass at 60 fps evens out what is left of each key's jolt
        const src = Float32Array.from(vals), N = steps + 1;
        for (let i = 0; i < N; i++) {
          const a = loop ? (i === 0 ? N - 2 : i - 1) : Math.max(0, i - 1), b = loop ? (i === N - 1 ? 1 : i + 1) : Math.min(N - 1, i + 1);
          if (!loop && (i === 0 || i === N - 1)) continue;
          let len = 0;
          for (let c = 0; c < d; c++) { const v = (src[a * d + c] + 2 * src[i * d + c] + src[b * d + c]) / 4; vals[i * d + c] = v; len += v * v; }
          if (isQ) { len = Math.sqrt(len) || 1; for (let c = 0; c < 4; c++) vals[i * 4 + c] /= len; }
        }
      }
      return new tr.constructor(tr.name, times, vals);
    });
    const c2 = new THREE.AnimationClip(clip.name, clip.duration, out, clip.blendMode); c2.userData = { ...(clip.userData || {}), smoothed: true, loop }; return c2;
  });
}
export function createBodyLife(THREE, root) {
  const find = re => { let b = null; root.traverse(o => { if (!b && o.isBone && re.test(o.name)) b = o; }); return b; };
  const parts = [[find(/^(chest|spine2|mixamorigspine2|upperchest)$/i), 0.010, 0.23, 'x'], [find(/^(spine|spine1|mixamorigspine1?)$/i), 0.005, 0.23, 'x'],
    [find(/^(neck|mixamorigneck)$/i), 0.004, 0.11, 'y'], [find(/^(head|mixamorighead)$/i), 0.006, 0.07, 'z']].filter(p => p[0]);
  if (parts.length < 2) return null;   // not a body (a car, a prop)
  const base = parts.map(() => new THREE.Quaternion()), q = new THREE.Quaternion(), ax = { x: new THREE.Vector3(1, 0, 0), y: new THREE.Vector3(0, 1, 0), z: new THREE.Vector3(0, 0, 1) };
  let saved = false;
  return {
    on: true,
    pre() { if (saved) parts.forEach((p, i) => p[0].quaternion.copy(base[i])); },
    post(t) {
      parts.forEach((p, i) => base[i].copy(p[0].quaternion)); saved = true; if (!this.on) return;
      parts.forEach(([b, amp, hz, a], i) => { const w = Math.sin(t * 2 * Math.PI * hz) + 0.35 * Math.sin(t * 2 * Math.PI * hz * 2.7 + i); b.quaternion.multiply(q.setFromAxisAngle(ax[a], amp * w)); });
    }
  };
}
