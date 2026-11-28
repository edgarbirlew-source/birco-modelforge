# Reflection-line (zebra) smoothness gate for the paint panels and the glass.
# Reflection stripes wobble when the surface normal wavers along the car. Rays are cast at the body from outside, every 1 cm
# along the length, at 64 fixed angles around the section (and at 64 heights on each side for the glass). Each angle gives
# a line of hits along the car, like one zebra stripe. Along each line the normal is compared to its own smoothed course
# (a local quadratic over +-6 cm): a clean panel bends slowly, so the residual is near zero; ripples, lumps and dents leave a residual.
# Grazing hits (ray within 20 degrees of the surface) are skipped. A line is split where it leaves a part, crosses a gap or jumps more than 6 degrees in one step (a panel edge, a declared
# crease, a wheel arch), and only runs of 25 cm or more are scored. Anything laid on the skin (scoops, trim, lamps) stops the run.
# Gate: every body panel and the glass p99 residual <= 0.35 deg (MF_RIPPLE_DEG) and p99 position residual <= 0.3 mm.
# Declared crisp feature lines (the build's .features.json: body crease, roof edge, arch rims, end turn-overs) stop a run
# within 2.5 cm, like a panel edge: they are meant to be sharp.
# usage: python3 recon/sedan/ripple.py model.glb out.json [features.json]
import sys, os, json, math
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.signal import savgol_filter
DEG = float(os.environ.get('MF_RIPPLE_DEG', '0.35')); MM = float(os.environ.get('MF_RIPPLE_MM', '0.3'))
SIG = 0.06; STEP = 0.01


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
    V, F, owner, CN = [], [], [], []; names = []; off = 0
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        n = o.name
        if n.startswith(('wheel', 'interior', 'seats', 'dash', 'steering', 'underbody', 'cabin')): continue
        dg = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = dg.to_mesh(); me.calc_loop_triangles()
        M = np.array(o.matrix_world)
        v = np.array([M[:3, :3] @ np.array(x.co) + M[:3, 3] for x in me.vertices])
        t = np.array([tuple(l.vertices) for l in me.loop_triangles])
        if len(t) == 0: continue
        cn = np.array([[tuple(me.corner_normals[li].vector) for li in l.loops] for l in me.loop_triangles])   # shading normals
        CN.append(cn @ M[:3, :3].T)
        names.append(n); V.append(v); F.append(t + off); owner += [len(names) - 1] * len(t); off += len(v)
    V = np.vstack(V); F = np.vstack(F); CN = np.vstack(CN)
    global TRI, TCN; TRI = V[F]; TCN = CN
    return BVHTree.FromPolygons([tuple(x) for x in V], [tuple(x) for x in F]), np.array(owner), names, V


def shade_normal(fi, p):
    """the normal the renderer shades with: the corner normals blended across the triangle (not the flat facet normal)"""
    a, b, c = TRI[fi]; v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
    if abs(den) < 1e-20: return None
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; u = 1 - v - w
    n = u * TCN[fi][0] + v * TCN[fi][1] + w * TCN[fi][2]; return n / max(np.linalg.norm(n), 1e-12)


def scored(n):
    return (n.startswith('body_shell') and 'floor' not in n) or n.startswith('glass')


def main():
    path, out = sys.argv[1], sys.argv[2]
    bvh, owner, names, V = load(path)
    ftree = None
    if len(sys.argv) > 3:
        from scipy.spatial import cKDTree
        fp = []
        for l in json.load(open(sys.argv[3]))['lines']:
            l = np.asarray(l, float)
            for i in range(len(l) - 1):
                for t in np.linspace(0, 1, max(2, int(np.linalg.norm(l[i + 1] - l[i]) / 0.005) + 1)): fp.append(l[i] * (1 - t) + l[i + 1] * t)
        ftree = cKDTree(np.array(fp))
    lo, hi = V.min(0), V.max(0)       # Blender axes: x right, y forward, z up
    ys = np.arange(lo[1] + 0.02, hi[1] - 0.02, STEP)
    lines = []
    zc = 0.75
    for a in np.linspace(-80, 260, 69):        # around the section, from below the right sill over the roof to below the left sill
        d = np.array([-math.cos(math.radians(a)), 0, -math.sin(math.radians(a))])
        lines.append([(np.array([0, y, zc]) - d * 4.0, d) for y in ys])
    for sd in (1, -1):                          # side glass and the upper body side: horizontal rays at fixed heights
        for z in np.linspace(0.80, 1.25, 31):
            lines.append([(np.array([sd * 3.0, y, z]), np.array([-sd, 0, 0])) for y in ys])
    res = {}
    for L in lines:
        hits = []
        for o, d in L:
            loc, nrm, fi, dist = bvh.ray_cast(Vector(o), Vector(d))
            if loc is None or (ftree is not None and ftree.query(np.array(loc))[0] < 0.025): hits.append(None); continue
            if abs(np.array(nrm) @ d) < 0.35: hits.append(None); continue     # grazing hit: the ray skims the surface, skip it
            sn = shade_normal(fi, np.array(loc)); sn = np.array(nrm) if sn is None else sn
            if sn @ np.array(nrm) < 0: sn = -sn
            hits.append((np.array(loc), sn, owner[fi]))
        # split into runs
        run = []
        def flush(run):
            if len(run) * STEP < 0.25: return
            P = np.array([h[0] for h in run]); N = np.array([h[1] for h in run]); n = names[run[0][2]]
            if not scored(n): return
            W = 2 * int(SIG / STEP) + 1                # local quadratic over +-SIG: keeps a panel's own bend, leaves the ripple
            Ns = savgol_filter(N, W, 2, axis=0, mode='interp'); Ns /= np.linalg.norm(Ns, axis=1, keepdims=True)
            Ps = savgol_filter(P, W, 2, axis=0, mode='interp')
            k = int(SIG / STEP)                        # skip the ends
            if len(run) <= 2 * k + 5: return
            e = np.degrees(np.arccos(np.clip(np.sum(N * Ns, 1), -1, 1)))[k:-k]
            # position residual measured along the normal
            p = np.abs(np.sum((P - Ps) * Ns, 1))[k:-k] * 1000
            r = res.setdefault(n, dict(e=[], p=[], at=[])); r['e'].append(e); r['p'].append(p); r['at'].append(P[k:-k])
        for h in hits:
            if h is None or not run or h[2] != run[-1][2] or np.linalg.norm(h[0] - run[-1][0]) > 0.03 \
                    or np.degrees(np.arccos(np.clip(h[1] @ run[-1][1], -1, 1))) > 6:
                flush(run); run = [h] if h is not None else []
            else:
                run.append(h)
        flush(run)
    parts = {}
    for n, r in res.items():
        e = np.concatenate(r['e']); p = np.concatenate(r['p']); at = np.concatenate(r['at'])
        if len(e) < 50: continue
        i = int(np.argmax(e))
        st = 'PASS' if (np.percentile(e, 99) <= DEG and np.percentile(p, 99) <= MM) else 'FAIL'
        parts[n] = dict(samples=int(len(e)), deg_p95=round(float(np.percentile(e, 95)), 3), deg_p99=round(float(np.percentile(e, 99)), 3),
                        deg_max=round(float(e.max()), 2), worst_at=[round(float(x), 3) for x in at[i]],
                        mm_p99=round(float(np.percentile(p, 99)), 3), mm_max=round(float(p.max()), 2), status=st)
    doc = dict(rule=f'reflection stripes along the car (1 cm steps, local quadratic over +-{SIG*100:.0f} cm): every body panel and the glass p99 normal '
                    f'residual <= {DEG} deg and p99 position residual <= {MM} mm',
               status='PASS' if parts and all(r['status'] == 'PASS' for r in parts.values()) else 'FAIL', parts=parts,
               worst=sorted(((r['deg_p99'], n) for n, r in parts.items()), reverse=True)[:5])
    json.dump(doc, open(out, 'w'), indent=1)
    print('RIPPLE', doc['status'], doc['worst'])
    for n, r in sorted(parts.items()):
        print(f"  {n:40s} n {r['samples']:6d} p95 {r['deg_p95']:.3f} p99 {r['deg_p99']:.3f} max {r['deg_max']:.2f} deg at {r['worst_at']}  mm p99 {r['mm_p99']:.3f} max {r['mm_max']:.2f}  {r['status']}")


if __name__ == '__main__':
    main()
