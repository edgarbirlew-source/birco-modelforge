"""Build the teacup bucket GLB: body (UV-mapped, vector-painted texture), top rim, foot rim, pivot lugs, strap handle.
glTF metres, Y-up. Face looks along glTF -Z (the Workbench 'front' presets)."""
import json, os, sys, numpy as np, trimesh, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
import cupmodel as cm
import paint

HANDLE_H = float(os.environ.get('HANDLE_H', 0.55))


def body_uv(r, nt=192, z_floor=0.0):
    H = cm.H_ASSUMED; z = cm.ZS * H; rr = np.asarray(r) * H
    # resample the profile finer (monotone cubic-ish via np.interp on a dense grid)
    zd = np.linspace(0, H, 90); rd = np.interp(zd, z, rr)
    th = np.linspace(0, 2 * np.pi, nt + 1)
    X = rd[:, None] * np.cos(th); Y = rd[:, None] * np.sin(th); Z = np.broadcast_to(zd[:, None], X.shape)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    U = np.stack([np.broadcast_to(th[None] / (2 * np.pi), X.shape), np.broadcast_to(zd[:, None] / H, X.shape)], -1).reshape(-1, 2)
    m = nt + 1; F = []
    for i in range(len(zd) - 1):
        a = i * m + np.arange(nt); b = a + 1; c = a + m; d = b + m
        F.append(np.stack([a, b, d], -1)); F.append(np.stack([a, d, c], -1))
    F = np.concatenate(F)
    # inner wall (plain white, no UV needed -> map to a white texel). It stops at the floor: the foot is a hollow
    # pedestal, so the inside of the bucket ends at the neck, not at the table (rows below collapse onto the floor ring)
    zi = np.maximum(zd, z_floor); ri = np.maximum(np.interp(zi, z, rr) - 2.5, 1); Zi = np.broadcast_to(zi[:, None], X.shape)
    Vi = np.stack([ri[:, None] * np.cos(th), ri[:, None] * np.sin(th), Zi], -1).reshape(-1, 3)
    Fi = F[:, ::-1] + len(V); Ui = np.tile([[0.5, 0.6]], (len(Vi), 1))
    # bottom cap (under the foot) and the inside floor
    nb = len(V) + len(Vi); j = np.arange(nt); cap = np.array([[0, 0, 0.0], [0, 0, z_floor]])
    Fc = np.stack([j + 1, j, np.full(nt, nb)], -1); Ff = np.stack([len(V) + j, len(V) + j + 1, np.full(nt, nb + 1)], -1)
    V = np.concatenate([V, Vi, cap]); U = np.concatenate([U, Ui, [[0.5, 0.02], [0.5, 0.6]]]); F = np.concatenate([F, Fi, Fc, Ff])
    return V, F, U


def to_gltf(v):  # mm z-up (face at -y) -> m y-up (face at -z)
    v = np.asarray(v) / 1000.0
    return np.stack([-v[:, 0], v[:, 2], v[:, 1]], -1)   # proper rotation (det +1), no mirroring


def pbr(name, rgb, rough, tex=None):
    kw = dict(name=name, baseColorFactor=list(rgb) + [1.0], roughnessFactor=rough, metallicFactor=0.0, doubleSided=True)
    if tex is not None: kw['baseColorTexture'] = tex; kw['baseColorFactor'] = [1.0, 1.0, 1.0, 1.0]  # floats: trimesh reads ints as 0-255
    return trimesh.visual.material.PBRMaterial(**kw)


def main(fitp=f'{HERE}/work/fit/fit.json', out=f'{HERE}/out/teacup_bucket.glb'):
    rep = json.load(open(fitp)); r = np.array(rep['profile_frac'])
    # neck = narrowest profile point in the lower half
    k = int(np.argmin(r[: len(r) // 2])); z_neck = float(cm.ZS[k])
    tex, miss = paint.paint(r, rep['cams']['t1_face_front'], z_neck)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cv2.imwrite(f'{HERE}/out/paint_texture.png', tex)
    img = Image.fromarray(tex[..., ::-1]).resize((2400, 1024), Image.LANCZOS)
    V, F, U = body_uv(r, z_floor=(z_neck + 0.02) * cm.H_ASSUMED)
    # U v = height/H; trimesh flips v (OpenGL, v up) to glTF's v-down on export, so texture row 0 = top of bucket
    yellow = paint.COL['yellow']
    scene = trimesh.Scene()
    body = trimesh.Trimesh(to_gltf(V), F, process=False)
    body.visual = trimesh.visual.TextureVisuals(uv=U, material=pbr('paint_body', (1, 1, 1), 0.35, img))
    scene.add_geometry(body, node_name='body', geom_name='body')
    for name, (v, f) in (('rim_top', cm.top_rim(r)), ('rim_foot', cm.foot_rim(r)), ('pivot_lugs', cm.lugs(r)),
                         ('handle_strap', cm.handle_strap(r, h_frac=HANDLE_H))):
        g = trimesh.Trimesh(to_gltf(v), f, process=False); g.visual = trimesh.visual.TextureVisuals(material=pbr('plastic_yellow', yellow, 0.3))
        scene.add_geometry(g, node_name=name, geom_name=name)
    scene.export(out)
    tris = sum(len(g.faces) for g in scene.geometry.values())
    H = cm.H_ASSUMED
    info = dict(glb=os.path.basename(out), triangles=int(tris), face_shapes_missed=int(miss), neck_height_frac=round(z_neck, 3),
                size_mm_ASSUMED=dict(height_body=H, rim_diameter=round(2 * r[-1] * H, 1), foot_diameter=round(2 * r[0] * H, 1),
                                     neck_diameter=round(2 * r[k] * H, 1)),
                ratios=dict(rim_d_over_height=round(2 * r[-1], 3), foot_d_over_height=round(2 * r[0], 3)),
                parts=['body', 'rim_top', 'rim_foot', 'pivot_lugs', 'handle_strap'])
    json.dump(info, open(out.replace('.glb', '.json'), 'w'), indent=1); print(info)


if __name__ == '__main__':
    main(*sys.argv[1:])
