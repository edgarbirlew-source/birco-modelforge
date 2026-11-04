"""G3: visual-fidelity pass on the G2 whole-truck assembly (same frame, same lattices, same shared seams).

What changes against G2, and from which evidence (all marks in fixtures/f350/global_marks_g3.json, solved by
recon/global_solve.py into one record):
  wheels       tyre radius from the tyre TOP and BOTTOM marks (G2 used the top only, which sat ~30 px high in B); the tyre
               sits inboard of the marked wheel face (G2 centred it on the face); rim discs sized from rim-top marks;
               2024 silver dually wheels and 2026 black wheels stay in their own configuration
  front bumper aftermarket plate bumper from 3 two-view / one-view points per side (G2: an assumed box)
  bull bar     hoop from its top corner seen in BOTH photos (same physical corner, no symmetry); feet inferred
  headlamps    outer front edge from two new two-view points; inner edge still shares the grille-surround column
  scoop        opening width, height and rake from photo A rays on the fitted hood; length still assumed
  camper shell roof edge from two shell-roof marks (A only + bed-side-plane assumption); roof crown still unknown
  rear flares  arc radius and front/rear ends from flare marks (two views at the top and front, one view at the rear)
  mirrors      head front corners (B) + rear corners (A, B): an 8-corner head instead of an assumed box
Unchanged and still rough: cab roof crown, cab back, bed floor, tailgate, rear bumper, underside (coloured unknown).
usage: python recon/g3_assembly.py fixtures/f350/global_marks_g3.json g3_record.json out_dir
"""
import json, os, sys, copy
import numpy as np, trimesh, cv2
sys.path.insert(0, os.path.dirname(__file__))
import g2_assembly as g2
from g2_assembly import MEASURED, INFERRED, UNKNOWN, MIR, lerp, solid, box, arc_flare, edit_hood
from hood_bench import project


def tube(a, b, r=0.035):
    return trimesh.creation.cylinder(radius=r, segment=[a, b], sections=16)


def hull(pts):
    return trimesh.convex.convex_hull(np.asarray(pts, float))


def disc_x(centre, r, w):
    t = trimesh.creation.cylinder(radius=r, height=w, sections=48)
    t.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])); t.apply_translation(centre); return t


class Assembly3(g2.Assembly):
    def depth_scale(self, X):
        cam = self.cams[self.config]; Rm, _ = cv2.Rodrigues(np.asarray(cam['r'], float))
        return (Rm @ X + cam['t'])[2] / cam['f']

    def tyre_radius(self, which):
        w = self.marks['wheels']; hub = self.hubs[which] * (MIR if self.config == 'B' else 1); cam = self.cams[self.config]
        (uv,), _ = project(hub[None], cam); k = self.depth_scale(hub); r = []
        for key in ('tyre_top_', 'tyre_bottom_'):
            m = w.get(key + self.config, {}).get(which)
            if m: r.append(float(np.hypot(*np.subtract(m[:2], uv))) * k)
        self._tyre_src = getattr(self, '_tyre_src', {}); self._tyre_src[which] = len(r)
        # tyre centre height: midpoint of the top and bottom marks (the marked hub is the wheel FACE centre, which can sit
        # a few pixels off the tyre's centre in a photo taken from above)
        t_, b_ = w.get('tyre_top_' + self.config, {}).get(which), w.get('tyre_bottom_' + self.config, {}).get(which)
        self._tyre_dy = getattr(self, '_tyre_dy', {})
        self._tyre_dy[which] = float(-((t_[1] + b_[1]) / 2 - uv[1]) * k) if (t_ and b_) else 0.0
        return float(np.mean(r)) if r else 0.5

    def rim_radius(self, which):
        m = self.marks['wheels'].get('rim_top_' + self.config, {}).get(which)
        if not m: return None
        hub = self.hubs[which] * (MIR if self.config == 'B' else 1); (uv,), _ = project(hub[None], self.cams[self.config])
        return float(np.hypot(*np.subtract(m[:2], uv))) * self.depth_scale(hub)

    def derive(self):
        super().derive()
        yr = '2024' if self.config == 'A' else '2026'
        n = getattr(self, '_tyre_src', {})
        for wh in ('front', 'rear'):
            self.params[f'tyre_radius_{wh}_{yr}']['source'] = f'mean of hub-to-tyre-top and hub-to-tyre-bottom in photo {self.config} at the solved hub depth ({n.get(wh, 0)} marks)'
            self.par(f'tyre_centre_dy_{wh}_{yr}', self._tyre_dy.get(wh, 0.0), MEASURED, 'tyre centre height from the top/bottom midpoint, relative to the marked wheel-face centre')
        rr = self.rim_radius('front')
        if rr: self.par(f'rim_radius_front_{yr}', rr, MEASURED, f'hub to rim lip in photo {self.config}')
        P = self.P
        if 'shell_roof_front_top' in P:
            self.y_shell_top = self.par('shell_roof_y', 0.5 * (P['shell_roof_front_top'][1] + P['shell_roof_rear_top'][1]), INFERRED,
                                        'shell roof edge marks (A only) + bed-side-plane assumption; crown above the edge unknown')
            self.x_shell_edge = self.par('shell_roof_edge_half_width', P['shell_roof_front_top'][0], INFERRED, 'same marks, x tied to the bed side')

    def build(self):
        super().build(); P = self.P; C = self.surfaces; M = self.mounted
        # ---------------- headlamps: inner column shared with the grille surround, outer front edge from the new points
        if 'headlamp_front_outer_top' in P:
            nt = 12; SK = C['grille_surround'][0]; full = self._skirt
            inner = full[:, 2 * nt - 2]; rest = full[:, 2 * nt - 1:]
            ot, ob = P['headlamp_front_outer_top'], P['headlamp_front_outer_bottom']
            ys = inner[:, 1]; t = np.clip((ot[1] - ys) / max(1e-6, ot[1] - ob[1]), 0, 1)
            outer = lerp(ot, ob, t[:, None]); outer[:, 2] = np.maximum(outer[:, 2], inner[:, 2] + 0.005)
            H = np.concatenate([inner[:, None], outer[:, None], rest], 1)
            ev = np.array([[MEASURED, MEASURED] + [INFERRED] * rest.shape[1]] * H.shape[0])
            C['headlamp_R'] = (H, ev, 'lamp'); C['headlamp_L'] = (H[:, ::-1] * MIR, ev[:, ::-1], 'lamp')
        # ---------------- camper shell roof edge (2024 only)
        if self.config == 'A' and 'shell_roof_front_top' in P:
            zs = np.linspace(self.z_bed0, self.z_bed1, 6); rail = np.c_[np.full(6, self.x_bed), np.full(6, self.y_rail), zs]
            edge = np.c_[np.full(6, self.x_shell_edge), np.full(6, self.y_shell_top), zs]
            rows = [rail, np.c_[np.full(6, self.x_bed - 0.01), np.full(6, self.y_rail + 0.16), zs], lerp(rail, edge, 0.85), edge,
                    np.c_[np.zeros(6), np.full(6, self.y_shell_top + 0.04), zs]]
            SH = np.stack(rows, 1)
            evr = [INFERRED, INFERRED, INFERRED, INFERRED, UNKNOWN]
            ev = np.array([evr[::-1][:-1] + evr] * 6)
            C['camper_shell'] = (np.concatenate([SH * MIR, SH[:, ::-1][:, 1:]], 1), ev, 'shell')
            back = np.concatenate([SH * MIR, SH[:, ::-1][:, 1:]], 1)[-1]; low = back.copy(); low[:, 1] = self.y_rail
            C['shell_back'] = (np.stack([back, low]), UNKNOWN, 'glass')          # rear door of the shell: never seen
        # ---------------- bed floor (never seen in either photo): closes the bed between its sides, coloured unknown
        xs = np.linspace(-self.x_bed + 0.01, self.x_bed - 0.01, 6); yf = self.y_bed_bot + 0.12
        C['bed_floor'] = (np.stack([np.c_[xs, np.full(6, yf), np.full(6, self.z_bed0 + 0.01)], np.c_[xs, np.full(6, yf), np.full(6, self.z_bed1 - 0.01)]])[:, ::-1], UNKNOWN, 'paint')
        # ---------------- rear flares: radius and ends from the flare marks
        if 'rear_flare_top' in P:
            hubr = self.hubs['rear']; ft = P['rear_flare_top']; r_out = ft[1] - hubr[1]
            def ang(X): return float(np.arctan2(X[1] - hubr[1], X[2] - hubr[2]))
            a0 = ang(P['rear_flare_rear_bottom']); a1 = ang(P['rear_flare_front_bottom'])
            G = arc_flare(hubr, r_out - 0.20, r_out, self.x_bed - 0.02, ft[0], a0=min(a0, a1), a1=max(a0, a1))
            n = G.shape[0]; ev = np.array([[MEASURED if abs(a - np.pi / 2) < 0.6 else INFERRED] * 3 for a in np.linspace(min(a0, a1), max(a0, a1), n)])
            C['flare_rear_R'] = (G, ev, 'trim'); C['flare_rear_L'] = (G[:, ::-1] * MIR, ev, 'trim')
        # ---------------- wheels: tyre inboard of the marked wheel face; rim disc
        rim_mat = 'chrome' if self.config == 'A' else 'black'
        for k in [k for k in M if k.startswith('tyre_')]: del M[k]
        for wh in ('front', 'rear'):
            hub = self.hubs[wh].copy(); r = self.r_tyre[wh]; rr = self.rim_radius('front') or 0.6 * r
            pairs = [('F', 0.0, 0.29, 0.06)] if wh == 'front' else [('Router', 0.0, 0.28, 0.02), ('Rinner', -0.30, 0.28, 0.12)]
            for nm, dx, w, recess in pairs:
                c = hub + [dx - w / 2 + 0.03, self._tyre_dy.get(wh, 0.0), 0]   # tyre centre: inboard of the wheel face by half a width
                for side, X, ev in (('R', 1, MEASURED if dx == 0 else INFERRED), ('L', -1, INFERRED)):
                    cc = c * ([X, 1, 1]); M[f'tyre_{nm}_{side}' if wh == 'rear' else f'tyre_F{side}'] = (g2.tyre(cc, r, w, side), ev, 'tyre')
                    if dx == 0:
                        face = hub * [X, 1, 1] + [-X * recess, 0, 0]
                        M[f'rim_{"F" if wh == "front" else "R"}{side}'] = (disc_x(face, rr, 0.02), INFERRED if wh == 'rear' else ev, rim_mat)
        # ---------------- front bumper (aftermarket plate) and bull bar
        if 'bumper_top_rear_end' in P:
            tr, tf, bf = P['bumper_top_rear_end'], P['bumper_top_front_corner'], P['bumper_bottom_front_corner']
            br = np.array([tr[0], bf[1], tr[2]])
            # centre section: the bull-bar feet stand on its front edge (photo B), so its front sits at the hoop foot z
            zc = P['bullbar_top_corner'][2] + 0.12 if 'bullbar_top_corner' in P else tf[2] - 0.15
            cf_t = np.array([0.55, tf[1], zc]); cf_b = np.array([0.55, bf[1], zc + 0.03])
            top = np.stack([tr * MIR, tf * MIR, cf_t * MIR, cf_t, tf, tr]); bot = np.stack([br * MIR, bf * MIR, cf_b * MIR, cf_b, bf, br])
            G = np.stack([top, lerp(top, bot, 0.5), bot])
            ev = np.array([[MEASURED, MEASURED, INFERRED, INFERRED, MEASURED, MEASURED], [INFERRED] * 6, [INFERRED, MEASURED, INFERRED, INFERRED, MEASURED, INFERRED]])
            C['front_bumper'] = (G[::-1], ev[::-1], 'black'); M.pop('front_bumper', None)
        if 'bullbar_top_corner' in P:
            bc = P['bullbar_top_corner']; foot_y = P['bumper_top_front_corner'][1]
            cR, cL = bc, bc * MIR
            M['bullbar'] = (trimesh.util.concatenate([tube(cR, cL), tube(cR, [cR[0], foot_y, cR[2] + 0.12]), tube(cL, [cL[0], foot_y, cL[2] + 0.12])]), MEASURED, 'black')
        # ---------------- mirrors: 8-corner heads
        if 'mirror_head_front_top' in P:
            for side, X in (('R', 1), ('L', -1)):
                o = [P[n] * [X, 1, 1] for n in ('mirror_head_top_rear', 'mirror_head_bottom_rear', 'mirror_head_front_top', 'mirror_head_front_bottom')]
                inner = [q - [X * 0.12, 0, 0] for q in o]
                M['mirror_' + side] = (hull(o + inner), MEASURED if side == 'L' else INFERRED, 'trim')
        self.mounted = M
        return self


# the skirt lattice is built inside g2.build; capture it by re-running the same lines here
_orig_build = g2.Assembly.build
def _build_capture(self):
    r = _orig_build(self)
    nt = 12; F = self.F; path = np.concatenate([F[0, :nt][::-1] * MIR, F[0, 1:]], 0); sk = [path]
    for k, y in enumerate(np.linspace(0, 1, 4)[1:]):
        q = path.copy(); q[:, 2] = self.z_front if k == 0 else self.z_front - 0.01 * k
        q[:, 1] = path[:, 1] + (np.minimum(path[:, 1], self.y_grille_bot) - path[:, 1]) * y if k else path[:, 1] - 0.03
        sk.append(q)
    self._skirt = np.stack(sk); return r
g2.Assembly.build = _build_capture


def scoop_from_photo(asm):
    """scoop opening: bottom lip corners ray-cast onto the fitted hood (photo A); the top edge from the top-left corner's
    ray at its closest approach to the vertical line above the lip's left end (one view + 'same edge' assumption)."""
    sc = asm.marks.get('hood_children', {}).get('scoop_opening_A')
    if not sc: return None
    cam = asm.cams['A']; Rm, _ = cv2.Rodrigues(np.asarray(cam['r'], float)); o = -Rm.T @ cam['t']
    def ray(uv):
        d = Rm.T @ np.array([(uv[0] - cam['cx']) / cam['f'], (uv[1] - cam['cy']) / cam['f'], 1.0]); return d / np.linalg.norm(d)
    bl = asm.ray_to_hood(sc['bottom_left'][:2]); br = asm.ray_to_hood(sc['bottom_right'][:2])
    if bl is None: return None
    if br is None or abs(br[0] - (-bl[0])) > 0.25: br = bl * MIR; how = 'right lip end mirrored (scoop centred)'
    else: how = 'both lip ends ray-cast'
    d = ray(sc['top_left'][:2]); up = np.array([0, 1.0, 0])
    # closest point on the ray to the vertical line through bl
    w0 = o - bl; a, b, c_, dd, e = d @ d, d @ up, up @ up, d @ w0, up @ w0
    s = (b * e - c_ * dd) / (a * c_ - b * b); t = (a * e - b * dd) / (a * c_ - b * b)
    top = o + s * d; h = float(np.clip(top[1] - bl[1], 0.03, 0.25)); rake = float(np.clip(top[2] - bl[2], -0.05, 0.4))
    return {'bl': bl, 'br': br, 'h': h, 'rake': rake, 'how': how}


def hood_children3(self):
    out = g2.Assembly.hood_children(self)
    s = scoop_from_photo(self)
    if s:
        bl, br, h, rake = s['bl'], s['br'], s['h'], s['rake']; L = 0.55
        y = lambda X: self.hood.surface_y(X[0], X[2])[0]
        lipL = np.array([bl[0], y(bl), bl[2]]); lipR = np.array([br[0], y(br), br[2]])
        topL = lipL + [0, h, rake]; topR = lipR + [0, h, rake]
        backL = np.array([lipL[0] * 0.8, 0, lipL[2] + L]); backL[1] = y(backL) + 0.005
        backR = np.array([lipR[0] * 0.8, 0, lipR[2] + L]); backR[1] = y(backR) + 0.005
        m = hull([lipL, lipR, topL, topR, backL, backR, lipL + [0, 0.002, 0.01], lipR + [0, 0.002, 0.01]])
        out['hood_scoop'] = {'mesh': m, 'evidence': INFERRED, 'parent': 'hood',
                             'attachment': {'type': 'on_surface', 'hood_xz': [0.0, round(float(lipL[2] + L / 2), 3)]},
                             'source': f"opening from photo A: {s['how']}; height {h * 100:.0f} cm and rake {rake * 100:.0f} cm from the top-left corner ray; length 55 cm assumed"}
    return out
Assembly3.hood_children = hood_children3


if __name__ == '__main__':
    marks = json.load(open(sys.argv[1])); rec = json.load(open(sys.argv[2])); out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    for cfg, yr in (('A', '2024'), ('B', '2026')):
        asm = Assembly3(marks, rec, config=cfg).build()
        asm.export_glb(os.path.join(out, f'f350_g3_{yr}.glb'), layer='evidence'); asm.export_glb(os.path.join(out, f'f350_g3_{yr}_material.glb'))
        R = asm.record(); R['interface_check'] = asm.interface_check(); R['hood_fit_at_bounds'] = asm.hood_at_bound
        R['hood_fit_residual_medians'] = {k: round(float(np.median(np.abs(v))), 2) for k, v in asm.hood_res.items()}
        R['edit_tests'] = {'crown_only': {k: v for k, v in edit_hood(asm, {'crown_p': 1.0}).items() if k != 'hood'},
                           'widen_seam': {k: v for k, v in edit_hood(asm, {'seam_x1': 0.05}).items() if k != 'hood'}}
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from provenance_check import attach_basis; attach_basis(R['parameters'], cfg)  # MF-T27
        R['children_sources'] = {k: v['source'] for k, v in asm.children.items()}
        json.dump(R, open(os.path.join(out, f'f350_g3_assembly_{yr}.json'), 'w'), indent=1)
        print(cfg, len(R['components']), 'components;', len(R['interface_check']), 'interfaces; max gap',
              max(v['max_gap_mm'] for v in R['interface_check'].values()), 'mm')
        print('  params', json.dumps({k: v['value'] for k, v in R['parameters'].items() if 'tyre' in k or 'rim' in k or 'shell' in k}))
        print('  scoop', R['children_sources'].get('hood_scoop'))
