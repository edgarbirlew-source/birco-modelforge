"""Render each library part (hi and game versions) under the outdoor HDRI: python -m recon.g6.preview_lib OUT_DIR [part]"""
import sys, os, numpy as np
from . import blib as BL, bscene as BS


def text_glyphs(txt, size=1.0):
    """2D glyph triangulations from Blender's built-in font (text object -> mesh), as (V2, T, boundary edges)."""
    import bpy, bmesh
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.resolution_u = 6
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); bm.verts.index_update()
    V = np.array([v.co[:2] for v in bm.verts]); T = np.array([[v.index for v in f.verts] for f in bm.faces])
    B = [(e.verts[0].index, e.verts[1].index) for e in bm.edges if len(e.link_faces) == 1]
    # orient boundary edges consistently with the triangles
    Bo = []
    for f in bm.faces:
        vs = [v.index for v in f.verts]
        for i in range(3):
            a, b = vs[i], vs[(i + 1) % 3]
            e = bm.edges.get([bm.verts[a], bm.verts[b]])
            if e is not None and len(e.link_faces) == 1: Bo.append((a, b))
    bm.free(); bpy.data.objects.remove(o)
    return [(V, T, Bo)]


def lettering(od, rim_d, tw, rim_w, txt='GOODYEAR'):
    r_mid = (od / 2 + rim_d / 2 + 0.75) / 2 + 0.6
    zo = -rim_w / 2 + tw / 2 - 0.0
    g = text_glyphs(txt, 1.0)
    V2, T, B = g[0]; V2 = V2.copy(); V2[:, 1] = V2[:, 1] - V2[:, 1].min(); h = V2[:, 1].max(); V2[:, 1] /= h
    V2[:, 0] *= 1.25 / h
    out = []
    for start in (np.pi / 2, -np.pi / 2):
        out.append(BL.ring_text([(V2 * [1, 1], T, B)], r_mid, 1.25, zo - 0.25, raise_=0.07, start_ang=start + V2[:, 0].mean() / r_mid))
    return BL.merge(*out)


def main(out, which=None):
    import bpy
    os.makedirs(out, exist_ok=True)
    jobs = {
        'wheel': lambda hi: BL.wheel(15.0, 8.0, 26.0, 9.0, hi=hi, lettering=lettering(26.0, 15.0, 9.0, 8.0) if hi else None),
        'headlamp': lambda hi: BL.headlamp_unit(7.2, 5.6, 5.0, hi=hi),
        'taillight': lambda hi: BL.taillight_unit(2.9, hi=hi),
        'mirror': lambda hi: BL.bullet_mirror(3.9, hi=hi),
        'hood_pin': lambda hi: BL.hood_pin(1.0, hi=hi),
        'exhaust': lambda hi: BL.exhaust_tip(3.4, 7.0, hi=hi),
        'vent': lambda hi: BL.mesh_panel(11.0, 8.0, hi=hi),
    }
    views = {'wheel': ((0, -0.2, 0.75), 0.9), 'headlamp': ((0.12, -0.25, 0.3), 0.3), 'taillight': ((0.08, -0.12, 0.2), 0.18),
             'mirror': ((-0.25, -0.2, 0.16), 0.25), 'hood_pin': ((0.06, -0.06, 0.07), 0.08), 'exhaust': ((0.1, -0.15, 0.25), 0.3),
             'vent': ((0.0, -0.25, 0.35), 0.4)}
    for name, fn in jobs.items():
        if which and name != which: continue
        for hi in (True, False):
            BS.clear_scene(); BS.world_hdri(os.path.join(BS.HDRI_DIR, 'san_giuseppe_bridge_2k.hdr'), 1.0)
            ntri = 0
            for nm, V, F, mat in fn(hi):
                BS.obj(nm, V, F, mat, auto_smooth=40); ntri += len(F)
            loc, d = views[name]; BS.camera(loc=loc, target=(0, 0, 0.075 if name == 'mirror' else (-0.03 if name == 'wheel' else 0)), lens=50)
            for o in bpy.context.scene.objects:
                if o.type == 'MESH' and name == 'wheel': pass
            BS.cycles(48, (900, 700))
            BS.render(os.path.join(out, f'{name}_{"hi" if hi else "game"}.png')); print(name, hi, ntri, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
