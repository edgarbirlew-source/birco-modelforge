"""Build the final mug GLB from the fit: body + handle (white glaze), WIFEY decal (black, vector strokes).

R2: no photo pixels anywhere. The lettering is a set of vector strokes; the only thing taken from the photo is
WHERE each stroke end sits (p1, front view), ray-cast onto the fitted body through p1's solved camera.
Output (glTF, metres, Y-up): out/mug_wifey.glb with nodes body / handle / decal_WIFEY / interior_stain(optional).
"""
import json, os, sys, numpy as np, trimesh
import mugmodel as mm
import fit as ft

HERE = os.path.dirname(os.path.abspath(__file__))
# stroke vertices in p1 photo pixels (1500x2000), read off the photo; polylines
STROKES_P1 = {
    'W': [[(60, 68), (158, 530), (176, 295), (262, 545), (300, 100)]],
    'I': [[(366, 80), (400, 548)]],
    'F': [[(455, 80), (465, 548)], [(455, 82), (510, 84)], [(455, 210), (485, 210)]],
    'E': [[(562, 75), (595, 538)], [(562, 75), (630, 88)], [(565, 198), (600, 196)], [(595, 538), (645, 535)]],
    'Y': [[(680, 75), (748, 270)], [(780, 62), (748, 270), (728, 522)]],
}
STROKE_W_MM = 1.0     # measured below from p1 (stroke ~4 px at ~0.24 mm/px), rounded
LIFT = 0.12           # decal sits 0.12 mm proud of the glaze (z-fight free, still reads as print)


def to_photo_px(p):   # zoomed crop coords -> 750x1000 work coords
    return ((p[0] / 2 + 380) / 2, (p[1] / 2 + 580) / 2)


def cam_ray(cam, uv):
    R, t, C = ft.look_at(cam['az'], cam['el'], cam['d'], cam['roll'], np.array([cam['tx'], cam['ty'], cam['tz']]))
    d = R.T @ np.array([(uv[0] - ft.W / 2) / cam['f'], (uv[1] - ft.Hh / 2) / cam['f'], 1.0])
    return C, d / np.linalg.norm(d)


def decal_mesh(body, cam):
    inter = trimesh.ray.ray_triangle.RayMeshIntersector(body)
    V, F, misses = [], [], 0
    for letter, polys in STROKES_P1.items():
        for poly in polys:
            pts = []
            for a, b in zip(poly[:-1], poly[1:]):
                for t in np.linspace(0, 1, 24, endpoint=False):
                    pts.append(to_photo_px((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)))
            pts.append(to_photo_px(poly[-1]))
            P, N = [], []
            for uv in pts:
                C, d = cam_ray(cam, uv)
                loc, idx_ray, idx_tri = inter.intersects_location([C], [d], multiple_hits=False)
                if len(loc) == 0: misses += 1; continue
                P.append(loc[0]); N.append(body.face_normals[idx_tri[0]])
            P, N = np.array(P), np.array(N)
            T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
            B = np.cross(N, T); B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-12
            base = P + N * LIFT
            # extend ends by half a stroke width (round-ish caps)
            base[0] -= T[0] * STROKE_W_MM / 2; base[-1] += T[-1] * STROKE_W_MM / 2
            L, Rr = base - B * STROKE_W_MM / 2, base + B * STROKE_W_MM / 2
            o = sum(len(v) for v in V)
            V.append(np.concatenate([L, Rr]))
            n = len(P)
            for i in range(n - 1):
                F += [[o + i, o + n + i, o + i + 1], [o + i + 1, o + n + i, o + n + i + 1]]
    return trimesh.Trimesh(np.concatenate(V), np.array(F), process=False), misses


def to_gltf(m):   # mm, Z-up -> m, Y-up
    m = m.copy(); v = m.vertices.copy() / 1000.0
    m.vertices = np.stack([v[:, 0], v[:, 2], -v[:, 1]], -1)
    return m


def pbr(name, rgb, rough, metal=0.0):
    return trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=list(rgb) + [1.0], roughnessFactor=rough, metallicFactor=metal, doubleSided=True)


def main(fitp=f'{HERE}/work/fit/fit.json', out=f'{HERE}/out/mug_wifey.glb'):
    rep = json.load(open(fitp)); shape = rep['shape']; cam = rep['cams']['p1_front_WIFEY']
    vb, fb = mm.body_mesh(shape, nz=64, nt=160); body = trimesh.Trimesh(vb, fb, process=False)
    vh, fh = mm.handle_mesh(shape, m=96, k=32); handle = trimesh.Trimesh(vh, fh, process=False)
    decal, misses = decal_mesh(body, cam)
    glaze = pbr('glaze_white', (0.93, 0.91, 0.86), 0.12)          # warm off-white glaze (colour picked, not sampled)
    ink = pbr('decal_black', (0.02, 0.02, 0.02), 0.35)
    scene = trimesh.Scene()
    for name, m, mat in (('body', body, glaze), ('handle', handle, glaze), ('decal_WIFEY', decal, ink)):
        g = to_gltf(m); g.visual = trimesh.visual.TextureVisuals(material=mat); scene.add_geometry(g, node_name=name, geom_name=name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.export(out)
    tris = sum(len(g.faces) for g in scene.geometry.values())
    info = dict(glb=os.path.relpath(out, HERE), triangles=int(tris), decal_ray_misses=int(misses),
                bbox_mm=dict(zip(['x', 'y', 'z'], np.round(np.ptp(np.concatenate([vb, vh]), axis=0), 1).tolist())),
                parts=['body', 'handle', 'decal_WIFEY'], materials=['glaze_white', 'decal_black'])
    json.dump(info, open(out.replace('.glb', '.json'), 'w'), indent=1)
    print(info)


if __name__ == '__main__':
    main(*sys.argv[1:])
