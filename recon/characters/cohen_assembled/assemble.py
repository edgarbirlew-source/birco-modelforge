# Full Cohen preview: the cohen_layers_v1 body, hands and photo outfit (top, bottoms, shoes) with a v7-face head
# candidate (ears12) put on in place of the old scan head and photo hair. Static (rest pose), for owner review only.
# The v7 head was built in the scan's own coordinates, so it lands on the body with no transform (median gap 1.5-2 mm).
# Usage: python assemble.py head_candidate.npz out.glb
import sys, glob, numpy as np, trimesh
REPO = '/home/claude/birco-modelforge/host/public/models/'
O = '/tmp/claude-0/cohen/v8/'
G = np.load(O + 'head_geo_c.npz', allow_pickle=True); col0 = np.nan_to_num(np.load(O + 'head_col.npy'), nan=0.5); nB = len(G['V'])
B = np.load(sys.argv[1])
head = trimesh.Trimesh(B['V'], B['F'], process=False)
u, c = np.unique(head.edges_sorted, axis=0, return_counts=True); bnd = np.zeros(len(B['V']), bool); bnd[np.unique(u[c == 1])] = True

def cull(g, name):
    """drop faces of the old body/outfit that the new head now covers (on or just under its surface)"""
    cen = g.triangles_center; keep = np.ones(len(cen), bool); m = cen[:, 1] > 1.08
    if m.any():
        import open3d as o3d
        rs_ = o3d.t.geometry.RaycastingScene(); rs_.add_triangles(head.vertices.astype(np.float32), head.faces.astype(np.uint32))
        q_ = rs_.compute_closest_points(o3d.core.Tensor(cen[m].astype(np.float32)))
        cp = q_['points'].numpy().astype(float); tid = q_['primitive_ids'].numpy().astype(int); d = np.linalg.norm(cen[m] - cp, axis=1)
        sgn = ((cen[m] - cp) * head.face_normals[tid]).sum(1)
        covered = ((sgn > 0) & (d < 0.012)) | ((sgn <= 0) & (d < 0.04))
        # body faces whose nearest head point is on the head's open lower edge are what joins the two: keep them
        u_, c_ = np.unique(head.edges_sorted, axis=0, return_counts=True); bv = np.zeros(len(head.vertices), bool); bv[np.unique(u_[c_ == 1])] = True
        for _ in range(4): bv[head.faces[bv[head.faces].any(1)].ravel()] = True
        covered &= ~bv[head.faces[tid]].any(1)
        keep[np.where(m)[0][covered]] = False
    print(f'{name}: kept {keep.sum()} of {len(keep)} faces')
    g = g.copy(); g.update_faces(keep); g.remove_unreferenced_vertices(); return g

sc = trimesh.Scene()
base = trimesh.load(REPO + 'data/cohen_layers_v1.glb')
clothes = {}
for f in ['top__photo', 'bottoms__photo', 'shoes__photo']:            # his own clothes; hair__photo is replaced by the v7 head
    t = trimesh.load(REPO + f'closet/cohen_layers_v1/{f}.glb')
    for n, g in t.geometry.items(): clothes[n] = g
# 1) the v7 head mesh carries a strip of the old scan's hoodie below the neck. Where that strip lies on his real hoodie
#    (top__photo) and is hoodie-coloured (grey, not skin), the real hoodie wins. Face and neck skin are never removed.
import open3d as o3d, cv2
top = clothes['top__photo']; cen = head.triangles_center
rs = o3d.t.geometry.RaycastingScene(); rs.add_triangles(top.vertices.astype(np.float32), top.faces.astype(np.uint32))
q = rs.compute_closest_points(o3d.core.Tensor(cen.astype(np.float32)))
d = np.linalg.norm(cen - q['points'].numpy(), axis=1)
hsv = cv2.cvtColor((np.clip(B['col'], 0, 1)[None] * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)[0].astype(float)
grey_v = hsv[:, 1] < 60                                                  # low saturation = hoodie
greyf = grey_v[B['F']].mean(1) > 0.5
fz = np.zeros(len(B['V']), bool); fz[int(G['nS']):int(G['nS']) + int(G['nface'])] = True
hood = (d < 0.02) & greyf & (cen[:, 1] < 1.34) & ~fz[B['F']].any(1)
# keep the cut clean: grow the removed set over isolated leftover grey islands next to it, drop tiny skin specks
print('head: hoodie strip faces removed', int(hood.sum()), 'of', len(hood))
head = head.copy(); head.update_faces(~hood)
# drop the small loose bits the trim leaves (dark specks on the neck): keep the one big head piece
lab = trimesh.graph.connected_component_labels(head.face_adjacency, node_count=len(head.faces))
head.update_faces(lab == np.bincount(lab).argmax())
keepv = np.unique(head.faces); hcol = B['col'][keepv]; head.remove_unreferenced_vertices()
print('head after trim:', len(head.faces), 'faces')
# under the jaw the approved paint is pale (that skin was hidden by the hood in every photo); now that the neck shows
# above the hoodie, pale neck skin is matched to his jaw skin. The face itself (canonical face part) keeps its paint.
fzv = fz[keepv]; hy = head.vertices[:, 1]
hs = cv2.cvtColor((np.clip(hcol, 0, 1)[None] * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)[0].astype(float)
jaw = fzv & (hy > 1.33) & (hy < 1.37) & (hs[:, 1] > 60)
jaw_rgb = np.median(np.clip(hcol[jaw], 0, 1), 0); Lj = jaw_rgb @ [0.3, 0.59, 0.11]
Lh = np.clip(hcol, 0, 1) @ [0.3, 0.59, 0.11]
front = ((head.vertices - head.vertices.mean(0)) @ G['fwd']) > -0.01
wn = (~fzv) & (hy < 1.36)
w8 = np.clip((1.365 - hy) / 0.02, 0, 1) * wn * np.maximum(np.clip((Lh - Lj * 1.1) / (Lj * 0.3), 0, 1),   # pale neck
                                                          np.clip((Lj * 0.75 - Lh) / (Lj * 0.3), 0, 1) * front * (hy < 1.335))  # dark hood shadow under the jaw
# under the jaw (not the face part, front half): one even skin tone, smoothed over the mesh so no blotches stay
w8 = np.maximum(w8, ((~fzv) & front & (hy < 1.36)).astype(float) * np.clip((1.36 - hy) / 0.012, 0, 1))
hcol = hcol * (1 - w8[:, None]) + jaw_rgb[None] * np.clip(Lh / Lj, 0.85, 1.1)[:, None] ** 0.3 * w8[:, None]
from scipy.sparse import coo_matrix, diags
E_ = np.r_[head.faces[:, [0, 1]], head.faces[:, [1, 2]], head.faces[:, [2, 0]]]
Aj = coo_matrix((np.ones(len(E_)), (E_[:, 0], E_[:, 1])), shape=(len(head.vertices),) * 2).tocsr(); Aj = ((Aj + Aj.T) > 0).astype(float)
Lp = diags(1 / np.maximum(np.asarray(Aj.sum(1)).ravel(), 1)) @ Aj
sm = hcol.copy()
for _ in range(30): sm = Lp @ sm
ws = np.clip(w8 * 1.5, 0, 1) * (~fzv)
hcol = hcol * (1 - ws[:, None]) + sm * ws[:, None]
print('neck skin matched on', int((w8 > 0).sum()), 'verts; jaw skin', jaw_rgb.round(3))
# his skin tone low on the head (jaw and nape skin, not hair), used to tint the visible neck of the old under-body
hsv2 = cv2.cvtColor((np.clip(hcol, 0, 1)[None] * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)[0].astype(float)
lowskin = (head.vertices[:, 1] < 1.36) & (hsv2[:, 1] > 60) & (hsv2[:, 2] > 90)
skin_lin = np.median(np.clip(hcol[lowskin], 0, 1) ** 2.2, 0); print('neck skin (linear)', skin_lin.round(3), int(lowskin.sum()))
# 2) old body: drop the old scan head, and under-body faces the new head now covers
for n, g in base.geometry.items():
    if n == 'body__base_2': print(n, 'dropped (old scan head)'); continue
    g = cull(g, n); cen2 = g.triangles_center
    keep = ~((cen2[:, 1] > 1.36) & (np.abs(cen2[:, 0]) < 0.13))     # old under-body skull above the jaw
    g.update_faces(keep); g.remove_unreferenced_vertices()
    if n in ('body__base', 'body__base_1'):
        # the old under-body neck now shows between the new head and the hoodie: give that part his face's skin tone
        cn = (g.triangles_center[:, 1] > 1.18) & (np.abs(g.triangles_center[:, 0]) < 0.11)
        if cn.any():
            nk = g.submesh([np.where(cn)[0]], append=True); rest = g.submesh([np.where(~cn)[0]], append=True)
            vc = np.asarray(nk.visual.to_color().vertex_colors)                       # texture sampled per vertex (sRGB)
            vc = np.broadcast_to(vc.reshape(-1, vc.shape[-1])[:, :3], (len(nk.vertices), 3)).astype(float) / 255
            vl = vc ** 2.2; lr = np.clip((vl @ [0.3, 0.59, 0.11]) / max(np.median(vl @ [0.3, 0.59, 0.11]), 1e-4), 0.88, 1.08)
            nk.visual = trimesh.visual.ColorVisuals(nk, vertex_colors=(np.clip(skin_lin[None] * lr[:, None], 0, 1) * 255).astype(np.uint8))  # his skin, no old hair specks
            sc.add_geometry(nk, geom_name=n + '__neck'); g = rest
    sc.add_geometry(g, geom_name=n)
for n, g in clothes.items():                                      # clothes stay whole (copy re-packs their attributes for export)
    g = cull(g, n) if n == 'top__photo' else g.copy()           # hoodie: drop the old scan neck skin the new head covers
    g.update_faces(np.ones(len(g.faces), bool)); g.remove_unreferenced_vertices()
    if n == 'top__photo':
        # the hoodie piece also carries a ring of the old scan's neck skin above the collar: match it to his skin
        tcn = g.triangles_center; fr = ((tcn - head.vertices.mean(0)) @ G['fwd']) > 0.0
        cn = (np.abs(tcn[:, 0]) < 0.125) & (((tcn[:, 1] > 1.20) & fr) | ((tcn[:, 1] > 1.275) & ~fr))   # above the collar / hood
        vc = np.asarray(g.submesh([np.where(cn)[0]], append=True).visual.to_color().vertex_colors)[:, :3].astype(float) / 255
        nk = g.submesh([np.where(cn)[0]], append=True); hsn = cv2.cvtColor((vc[None] * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)[0].astype(float)
        sk = (hsn[:, 1] > 45) | (hsn[:, 2] < 90)                 # skin, or dark hair specks (the grey hoodie is neither)
        sk_f = sk[nk.faces].mean(1) > 0.5
        if sk_f.any():
            nk2 = nk.submesh([np.where(sk_f)[0]], append=True)
            vc2 = np.asarray(nk2.visual.to_color().vertex_colors)[:, :3].astype(float) / 255
            L2 = vc2 @ [0.3, 0.59, 0.11]; tgt = jaw_rgb[None] * np.clip(L2 / max(np.median(L2), 1e-3), 0.8, 1.15)[:, None] ** 0.5
            nk2.visual = trimesh.visual.ColorVisuals(nk2, vertex_colors=(np.clip(tgt, 0, 1) ** 2.2 * 255).astype(np.uint8))
            sc.add_geometry(nk2, geom_name='top__neckskin')
            idx = np.where(cn)[0][sk_f]; m_ = np.ones(len(g.faces), bool); m_[idx] = False
            g.update_faces(m_); g.remove_unreferenced_vertices()
            print('hoodie: neck-skin faces re-toned', len(idx))
    sc.add_geometry(g, geom_name=n)
lin = lambda C: (np.clip(np.clip(C, 0, 1) ** 2.2, 0, 1) * 255).astype(np.uint8)
head.visual = trimesh.visual.ColorVisuals(head, vertex_colors=lin(hcol))
np.savez(sys.argv[2] + '.head.npz', keepv=keepv, V=head.vertices, F=head.faces, col=hcol)   # for talk_build.py (face rig)
import os
if not os.environ.get('NO_HEAD'): sc.add_geometry(head, geom_name='head__v7_candidate')
ec = col0[nB:nB + len(G['eyeV'])] if len(col0) > nB else np.full((len(G['eyeV']), 3), 0.9)
ev = trimesh.Trimesh(G['eyeV'], G['eyeF'], process=False); ev.visual = trimesh.visual.ColorVisuals(ev, vertex_colors=lin(ec))
if not os.environ.get('NO_HEAD'): sc.add_geometry(ev, geom_name='eyes__v7')
sc.export(sys.argv[2])
print('wrote', sys.argv[2], round(len(open(sys.argv[2], 'rb').read()) / 1e6, 2), 'MB', sum(len(g.faces) for g in sc.geometry.values()), 'tris')
