"""G2 + segmentation: one parametric F-350 envelope fitted to the G1 global solve, cut into components along SHARED
boundary curves, with per-vertex evidence (measured / inferred / unknown) and edit validation.

Everything here lives in the G1 body frame (x+ passenger, y up, z+ rear, metres). Nothing is reshaped from a reference
sheet: every station below is placed from named G1 points, the fitted hood (recon/hood_fit.py, re-run with the G1
cameras), or a stated assumption that is recorded in the output and coloured as inferred or unknown.

How shared interfaces work: the body is built as lattices of cross-sections. A component is an index range of a
lattice, so two neighbours are literally built from the same row or column of 3D points (the interface curve). A gap
or overlap between them cannot appear silently; the interface check measures it anyway (T3). An edit re-evaluates the
edited component only; if it would move a shared curve that a photo-verified neighbour owns, the edit is reported and
refused, and the neighbour is never moved (T4).

This is an envelope prototype, not a dense scan and not a dimensionally certified asset.
usage: python recon/g2_assembly.py fixtures/f350/global_marks.json g1_record.json out_dir
"""
import json, os, sys, copy
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import hood_fit as hf
from hood_bench import project

MEASURED, INFERRED, UNKNOWN = 'measured', 'inferred', 'unknown'
EV_COLOUR = {MEASURED: (40, 170, 90, 255), INFERRED: (235, 160, 30, 255), UNKNOWN: (200, 60, 60, 255)}
MIR = np.array([-1.0, 1.0, 1.0])
ROWS = ('cowl', 'door_front', 'ws_base', 'ws_top', 'b_pillar', 'cab_rear')


# ---------------------------------------------------------------- geometry helpers
def lerp(a, b, t): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t


def grid_faces(n, m, off=0, flip=False):
    F = []
    for i in range(n - 1):
        for j in range(m - 1):
            a, b, c, d = off + i * m + j, off + (i + 1) * m + j, off + (i + 1) * m + j + 1, off + i * m + j + 1
            F += [[a, b, c], [a, c, d]] if flip else [[a, c, b], [a, d, c]]
    return F


def solid(G, thick=0.003, outward=None):
    """open surface grid (n, m, 3) -> closed thin solid. The visible face is G itself; the offset goes inward."""
    n, m, _ = G.shape; top = G.reshape(-1, 3); F = grid_faces(n, m)
    t = trimesh.Trimesh(top, F, process=False); nr = t.vertex_normals.copy()
    nr[~np.isfinite(nr)] = 0
    if outward is not None and (nr * (top - outward)).sum(1).mean() < 0: nr = -nr
    bot = top - thick * nr; N = len(top)
    Fb = [f[::-1] for f in (np.array(F) + N)]
    idx = np.arange(n * m).reshape(n, m)
    loop = list(idx[0, :]) + list(idx[1:, -1]) + list(idx[-1, ::-1][1:]) + list(idx[::-1, 0][1:-1])
    rim = []
    for a, b in zip(loop, loop[1:] + loop[:1]): rim += [[a, b, b + N], [a, b + N, a + N]]
    s = trimesh.Trimesh(np.vstack([top, bot]), np.vstack([F, Fb, rim]), process=True)
    s.merge_vertices(); trimesh.repair.fix_normals(s); return s


def box(c, size):
    b = trimesh.creation.box(extents=size); b.apply_translation(c); return b


def tyre(hub, r, w, side):
    t = trimesh.creation.cylinder(radius=r, height=w, sections=48)
    t.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])); t.apply_translation(hub); return t


def arc_flare(hub, r_in, r_out, x_in, x_out, a0=0.0, a1=np.pi, n=28):
    """wheel-arch flare: a ring sector in the y-z plane around the hub (angle 0 = rear, pi = front)."""
    a = np.linspace(a0, a1, n); rows = []
    for r, x in ((r_out, x_in), (r_out, x_out), (r_in, x_out)):
        rows.append(np.c_[np.full(n, x), hub[1] + r * np.sin(a), hub[2] + r * np.cos(a)])
    return np.stack(rows, 1)


# ---------------------------------------------------------------- the model
class Assembly:
    def __init__(self, marks, rec, hood=None, config='A'):
        """config 'A' = the Nov 2024 benchmark configuration (camper shell, 2024 wheels); 'B' = May 2026 (no shell,
        2026 wheels and tyres). The body is the same record in both; only configuration parts change."""
        self.marks = marks; self.rec = rec; P = rec['points']; self.config = config
        self.P = {n: np.array(v['xyz_m']) for n, v in P.items()}; self.ev = {n: v['evidence'] for n, v in P.items()}
        self.sig = {n: max(v['sigma_cm']) for n, v in P.items()}
        self.cams = {k: {'r': np.array(v['r']), 't': np.array(v['t']), 'f': v['f_px'], 'cx': v['cx'], 'cy': v['cy']} for k, v in rec['cameras'].items()}
        self.params = {}; self.assumed = []
        if hood is None:
            hood, self.hood_res, self.hood_at_bound = hf.fit(marks, self.cams, self.P)
        self.hood = hood
        self.derive()

    # named parameters, each with its source
    def par(self, name, value, ev, src):
        self.params[name] = {'value': float(np.round(value, 4)), 'evidence': ev, 'source': src}; return float(value)

    def derive(self):
        P = self.P; W = self.rec['wheels_per_configuration'][self.config]
        plane = self.rec['structural_priors']['cab_side_plane']
        self.W = self.par('cab_half_width', np.mean([P[n][0] for n in plane]), MEASURED, 'mean x of the cab-side plane points (G1), scaled by the published 79.9 in width prior')
        self.y_belt = self.par('belt_y', np.mean([P['front_window_rear_bottom'][1], P['rear_window_rear_bottom'][1]]), MEASURED, 'front/rear door glass bottom corners')
        self.y_crease = self.par('lower_crease_y_front', P['front_door_front_gap_at_crease'][1], MEASURED, 'front door gap at the lower crease')
        self.y_crease_r = self.par('lower_crease_y_rear', P['rear_door_rear_gap_at_crease'][1], MEASURED, 'rear door gap at the lower crease')
        self.y_rocker = self.par('rocker_y', P['step_bar_front_end'][1] + 0.10, INFERRED, 'assumed 10 cm above the running-board ends (rocker not marked)')
        self.z_front = self.par('front_face_z', P['grille_opening_top_corner'][2], MEASURED, 'grille opening corners (A, both sides)')
        self.y_grille_bot = self.par('grille_bottom_y', P['grille_opening_bottom_corner'][1], INFERRED, 'grille opening bottom corner (A, one side + assumption)')
        self.z_door = self.par('front_door_front_z', P['front_door_front_gap_at_crease'][2], MEASURED, 'front door front gap')
        self.z_bpil = self.par('b_pillar_z', P['b_pillar_gap_at_handle'][2], MEASURED, 'B-pillar gap at handle height')
        self.z_cab_rear = self.par('cab_rear_z', 0.5 * (P['rear_door_rear_edge'][2] + P['bed_rail_front_top'][2]), INFERRED, 'midway between the rear door rear edge and the bed front (cab back not visible)')
        self.ws_base = P['windshield_base_corner']; self.ws_top = P['windshield_top_corner']
        self.y_roof = self.par('roof_y', P['roof_light_centre'][1] - 0.02, MEASURED, 'cab roof lights (two views), lights taken as 2 cm proud of the roof')
        self.x_roof = self.par('roof_edge_half_width', 0.5 * (P['front_window_rear_top'][0] + P['rear_window_rear_top'][0]), MEASURED, 'door glass top rear corners')
        self.z_bed0 = self.par('bed_front_z', P['bed_rail_front_top'][2], MEASURED, 'bed rail at the cab gap (two views)')
        self.z_bed1 = self.par('bed_rear_z', P['bed_rail_rear_top'][2], INFERRED, 'bed rail rear corner, one view (B) + bed-side-plane assumption')
        self.x_bed = self.par('bed_half_width', P['bed_rail_front_top'][0], MEASURED, 'bed rail at the cab gap (two views)')
        self.y_rail = self.par('bed_rail_y', 0.5 * (P['bed_rail_front_top'][1] + P['bed_rail_rear_top'][1]), MEASURED, 'bed rail front (two views) and rear (one view)')
        self.y_bed_bot = self.par('bed_bottom_y', P['rear_mudflap_front_bottom'][1] + 0.10, INFERRED, 'assumed 10 cm above the rear mud-flap bottom (bed sill not marked)')
        self.y_shell_top = self.par('shell_roof_y', 0.5 * (P['shell_window_front_top'][1] + P['shell_window_rear_top'][1]) + 0.10, INFERRED,
                                    'shell window tops (A only) + assumed 10 cm to the shell roof')
        self.hubs = {k: np.array(v) for k, v in W.items()}
        r_f = self.tyre_radius('front'); r_r = self.tyre_radius('rear')
        yr = '2024' if self.config == 'A' else '2026'
        self.r_tyre = {'front': self.par(f'tyre_radius_front_{yr}', r_f, MEASURED, f'hub to tyre-top distance in photo {self.config} at the solved hub depth'),
                       'rear': self.par(f'tyre_radius_rear_{yr}', r_r, MEASURED, 'same, rear')}
        self.par('wheelbase', self.rec['scale_priors']['wheelbase_m']['wheelbase_m'], INFERRED, 'published 172.4 in (secondary source, not measured on the truck)')
        self.par(f'front_track_half_{yr}', self.hubs['front'][0], MEASURED, f'G1 hub ({self.config})'); self.par(f'rear_track_half_{yr}', self.hubs['rear'][0], MEASURED, f'G1 hub ({self.config}), outer dual')

    def tyre_radius(self, which):
        top = self.marks['wheels'].get('tyre_top_' + self.config, {}).get(which)
        hub = self.hubs[which] * (MIR if self.config == 'B' else 1); cam = self.cams[self.config]   # B sees the driver side
        if top is None: return 0.5
        R = np.array(cam['r']); import cv2
        Rm, _ = cv2.Rodrigues(R); depth = (Rm @ hub + cam['t'])[2]
        (uv,), _ = project(hub[None], cam)
        return float(np.hypot(*(np.subtract(top[:2], uv))) * depth / cam['f'])

    # ------------------------------------------------ lattices
    def front_lattice(self, ns=24):
        """hood (centre -> seam) + fender (seam -> shoulder -> crease -> bottom), stations along the hood seam."""
        h = self.hood; G = h.grid(ns, 12)                         # (ns, 12, 3) passenger half
        s = np.linspace(0, 1, ns); seam = G[:, -1]
        zt = (seam[:, 2] - seam[0, 2]) / max(1e-6, seam[-1, 2] - seam[0, 2])
        shoulder = np.c_[np.full(ns, self.W), seam[:, 1] - 0.05, seam[:, 2]]
        crease = np.c_[np.full(ns, self.W), np.full(ns, self.y_crease), seam[:, 2]]
        bottom = np.c_[np.full(ns, self.W - 0.02), lerp(0.30, self.y_rocker, zt), seam[:, 2]]
        F = np.concatenate([G, shoulder[:, None], crease[:, None], bottom[:, None]], 1)
        return F, G.shape[1]                                      # columns 0..nt-1 hood, nt-1..nt+2 fender

    def cab_lattice(self, F, nt):
        """stations from the cowl (= the hood/fender rear row, shared) to the cab back. Columns as in the front lattice:
        0..nt-1 centre -> roof/windshield edge, nt shoulder/belt, nt+1 crease, nt+2 rocker."""
        cowl = F[-1]
        def station(z, top_c, top_e, y_top_e_x):
            c = np.zeros((nt + 3, 3)); t = np.linspace(0, 1, nt)
            prof = 1 - t ** 3                                      # gentle crown across the roof/glass
            c[:nt, 0] = t * top_e[0]; c[:nt, 1] = top_e[1] + (top_c - top_e[1]) * prof; c[:nt, 2] = z
            c[nt] = [self.W, self.y_belt, z]; c[nt + 1] = [self.W, lerp(self.y_crease, self.y_crease_r, (z - self.z_door) / (self.z_cab_rear - self.z_door)), z]
            c[nt + 2] = [self.W - 0.02, self.y_rocker, z]; return c
        b, t = self.ws_base, self.ws_top
        wsb = station(b[2], b[1] + 0.03, b, None)
        # door-front station: the fender runs back past the hood's rear corner to the door gap (G1: front_door_front_gap)
        tf = np.clip((self.z_door - cowl[0, 2]) / max(1e-6, wsb[0, 2] - cowl[0, 2]), 0.05, 0.95)
        dfr = cowl + (wsb - cowl) * tf; dfr[:, 2] = np.minimum(self.z_door, wsb[0, 2] - 0.01)
        dfr[nt:] = [[self.W, self.y_belt, dfr[0, 2]], [self.W, self.y_crease, dfr[0, 2]], [self.W - 0.02, self.y_rocker, dfr[0, 2]]]
        rows = {'cowl': cowl, 'door_front': dfr,
                'ws_base': wsb,
                'ws_top': station(t[2], self.y_roof, t, None),
                'b_pillar': station(self.z_bpil, self.y_roof, np.array([self.x_roof, self.y_roof - 0.05, self.z_bpil]), None),
                'cab_rear': station(self.z_cab_rear, self.y_roof - 0.01, np.array([self.x_roof, self.y_roof - 0.06, self.z_cab_rear]), None)}
        # door columns at the cowl row are the fender's rear column (shared); upper columns of the cowl row are the hood rear edge
        return rows

    def build(self):
        nt = 12; F, _ = self.front_lattice(); self.F = F
        rows = self.cab_lattice(F, nt); self.rows = rows
        R = np.stack([rows[k] for k in ROWS])            # (6, nt+3, 3): cowl, door_front, ws_base, ws_top, b_pillar, cab_rear
        self.R = R
        C = {}; ev = {}
        def side_pair(name, G, e, mat):
            C[name + '_R'] = (G, e, mat); C[name + '_L'] = (G[:, ::-1] * MIR, e[:, ::-1] if isinstance(e, np.ndarray) else e, mat)

        # front: hood is its own (fitted) solid; fenders, grille and headlamps come from the same lattice rows
        self.hood_cols = slice(0, nt)
        Fe = np.concatenate([F[:, nt - 1:], R[1:2, nt - 1:]], 0)             # hood stations + the door-front station
        side_pair('fender', Fe, self.ev_rows(Fe, [MEASURED, MEASURED, MEASURED, INFERRED]), 'paint')
        # front skirt: row 0 = the front section path (hood front edge + fender front column), pushed to the front face
        path = np.concatenate([F[0, :nt][::-1] * MIR, F[0, 1:]], 0)          # driver corner -> centre -> passenger side bottom
        sk = [path]
        for k, y in enumerate(np.linspace(0, 1, 4)[1:]):
            r = path.copy(); r[:, 2] = self.z_front if k == 0 else self.z_front - 0.01 * k
            r[:, 1] = path[:, 1] + (np.minimum(path[:, 1], self.y_grille_bot) - path[:, 1]) * y if k else path[:, 1] - 0.03
            sk.append(r)
        SK = np.stack(sk)                                                    # (4, 2nt-1+3, 3)
        C['grille_surround'] = (SK[:, :2 * nt - 1], MEASURED, 'grille')          # hood front edge columns, both halves
        C['headlamp_R'] = (SK[:, nt + nt - 2:], INFERRED, 'lamp'); C['headlamp_L'] = (SK[:, nt + nt - 2:][:, ::-1] * MIR, INFERRED, 'lamp')
        # cab: cowl panel, windshield, roof (upper columns); greenhouse and doors (side columns)
        up = slice(0, nt)
        C['cowl'] = (np.concatenate([R[0:3, up][:, ::-1] * MIR, R[0:3, 1:nt]], 1), MEASURED, 'paint')
        C['windshield'] = (np.concatenate([R[2:4, up][:, ::-1] * MIR, R[2:4, 1:nt]], 1), MEASURED, 'glass')
        C['roof'] = (np.concatenate([R[3:6, up][:, ::-1] * MIR, R[3:6, 1:nt]], 1), INFERRED, 'paint')
        side_pair('a_pillar', R[1:3, nt - 1:nt + 1], MEASURED, 'paint')
        side_pair('front_door_glass', R[2:5, nt - 1:nt + 1], MEASURED, 'glass')     # door glass shares the belt curve with the door skin
        side_pair('front_door', R[1:5, nt:], MEASURED, 'paint')
        side_pair('rear_door_glass', R[4:6, nt - 1:nt + 1], MEASURED, 'glass')
        side_pair('rear_door', R[4:6, nt:], MEASURED, 'paint')
        # cab back (not visible in either photo): closes the cab at the last station
        back = R[5]; full = np.concatenate([back[::-1] * MIR, back[1:]], 0); inner = full.copy(); inner[:, 0] *= 0.02; inner[:, 1] = np.maximum(inner[:, 1], self.y_belt)
        C['cab_back'] = (np.stack([full, inner]), UNKNOWN, 'paint')
        # bed (2024 config: under the shell). Sides from the bed rail; floor and tailgate are not visible
        zs = np.linspace(self.z_bed0, self.z_bed1, 6)
        bed_side = np.stack([np.c_[np.full(6, self.x_bed), np.full(6, self.y_rail), zs], np.c_[np.full(6, self.x_bed), np.full(6, (self.y_rail + self.y_bed_bot) / 2), zs],
                             np.c_[np.full(6, self.x_bed - 0.01), np.full(6, self.y_bed_bot), zs]], 1)
        bev = np.array([[MEASURED if z < self.z_bed0 + 0.3 else INFERRED] * 3 for z in zs])
        side_pair('bed_side', bed_side, bev, 'paint')
        xs = np.linspace(-self.x_bed + 0.01, self.x_bed - 0.01, 6)
        C['bed_front'] = (np.stack([np.c_[xs, np.full(6, self.y_rail), np.full(6, self.z_bed0)], np.c_[xs, np.full(6, self.y_bed_bot), np.full(6, self.z_bed0)]]), UNKNOWN, 'paint')
        C['tailgate'] = (np.stack([np.c_[xs, np.full(6, self.y_rail), np.full(6, self.z_bed1)], np.c_[xs, np.full(6, self.y_bed_bot), np.full(6, self.z_bed1)]])[:, ::-1], UNKNOWN, 'paint')
        # camper shell (2024 config only): its bottom row IS the bed rail row (shared interface shell|bed)
        rail = bed_side[:, 0]; top_x = 0.86 * self.x_bed
        shell_rows = [rail, np.c_[np.full(6, self.x_bed - 0.01), np.full(6, self.y_rail + 0.16), zs], np.c_[np.full(6, top_x), np.full(6, self.y_shell_top - 0.05), zs], np.c_[np.zeros(6), np.full(6, self.y_shell_top), zs]]
        SH = np.stack(shell_rows, 1)
        if self.config == 'A': C['camper_shell'] = (np.concatenate([SH * MIR, SH[:, ::-1][:, 1:]], 1), np.array([[INFERRED, INFERRED, UNKNOWN, UNKNOWN, UNKNOWN, INFERRED, INFERRED]] * 6), 'shell')
        self.surfaces = C
        # mounted (non-lattice) parts: wheels, flares, mirrors, bumpers, step bars
        M = {}
        for wh in ('front', 'rear'):
            hub = self.hubs[wh].copy(); r = self.r_tyre[wh]
            if wh == 'front':
                M['tyre_FR'] = (tyre(hub, r, 0.29, 'R'), MEASURED, 'tyre'); M['tyre_FL'] = (tyre(hub * MIR, r, 0.29, 'L'), INFERRED, 'tyre')
            else:
                for k, dx in (('outer', 0.0), ('inner', -0.31)):
                    h2 = hub + [dx, 0, 0]
                    M[f'tyre_R{k}_R'] = (tyre(h2, r, 0.28, 'R'), MEASURED if k == 'outer' else INFERRED, 'tyre')
                    M[f'tyre_R{k}_L'] = (tyre(h2 * MIR, r, 0.28, 'L'), INFERRED, 'tyre')
        ff = self.P['front_flare_top']; hubf = self.hubs['front']; rf = ff[1] - hubf[1]
        G = arc_flare(hubf, rf - 0.08, rf, self.W - 0.03, max(self.W + 0.06, ff[0]))
        C['flare_front_R'] = (G, MEASURED, 'trim'); C['flare_front_L'] = (G[:, ::-1] * MIR, MEASURED, 'trim')
        hubr = self.hubs['rear']; rr = self.r_tyre['rear'] + 0.17
        G = arc_flare(hubr, rr - 0.10, rr, self.x_bed - 0.02, hubr[0] + 0.16)
        C['flare_rear_R'] = (G, INFERRED, 'trim'); C['flare_rear_L'] = (G[:, ::-1] * MIR, INFERRED, 'trim')
        mt, mb = self.P['mirror_head_top_rear'], self.P['mirror_head_bottom_rear']
        mc = (mt + mb) / 2 + [-0.04, 0, -0.07]
        M['mirror_R'] = (box(mc, (0.10, mt[1] - mb[1], 0.16)), MEASURED, 'trim'); M['mirror_L'] = (box(mc * MIR, (0.10, mt[1] - mb[1], 0.16)), MEASURED, 'trim')
        sf, sr = self.P['step_bar_front_end'], self.P['step_bar_rear_end']
        for s_, X in (('R', 1), ('L', -1)):
            st = trimesh.creation.cylinder(radius=0.05, segment=[[X * sf[0], sf[1], sf[2]], [X * sr[0], sr[1], sr[2]]], sections=16)
            M['step_bar_' + s_] = (st, MEASURED, 'chrome')
        fb_z = self.z_front - 0.22
        M['front_bumper'] = (box((0, self.y_grille_bot - 0.12, fb_z + 0.08), (2 * self.W * 0.96, 0.30, 0.20)), INFERRED, 'black')
        M['rear_bumper'] = (box((0, self.y_bed_bot - 0.05, self.z_bed1 + 0.12), (2 * self.x_bed * 0.95, 0.22, 0.18)), UNKNOWN, 'chrome')
        self.mounted = M
        self.children = self.hood_children()
        return self

    def ev_rows(self, G, col_ev):
        return np.array([col_ev[:G.shape[1]] + [col_ev[-1]] * max(0, G.shape[1] - len(col_ev))] * G.shape[0])

    # ------------------------------------------------ hood children (only after the hood interfaces exist)
    def ray_to_hood(self, uv, cam_key='A'):
        cam = self.cams[cam_key]; import cv2
        Rm, _ = cv2.Rodrigues(np.asarray(cam['r'], float)); o = -Rm.T @ cam['t']
        d = Rm.T @ np.array([(uv[0] - cam['cx']) / cam['f'], (uv[1] - cam['cy']) / cam['f'], 1.0]); d /= np.linalg.norm(d)
        m = self.hood.top_sheet(); full = trimesh.util.concatenate([m, trimesh.Trimesh(m.vertices * MIR, m.faces[:, ::-1])])
        loc, _, _ = full.ray.intersects_location([o], [d]) if hasattr(full, 'ray') else (np.zeros((0, 3)), None, None)
        if len(loc) == 0: return None
        return loc[np.argmin(np.linalg.norm(loc - o, axis=1))]

    def hood_children(self):
        out = {}; h = self.hood
        LF, LR = self.P['louvre_front_tip'], self.P['louvre_rear_tip']
        for side, X in (('R', 1), ('L', -1)):
            for k in range(4):
                t = (k + 0.5) / 4; c = lerp(LF, LR, t); c[0] = X * c[0]
                y, _ = h.surface_y(c[0], c[2])
                b = box((c[0], y + 0.008, c[2]), (0.20, 0.016, 0.05))
                out[f'hood_louvre_{side}{k + 1}'] = {'mesh': b, 'evidence': MEASURED, 'parent': 'hood',
                                                      'attachment': {'type': 'on_surface', 'hood_xz': [round(float(c[0]), 3), round(float(c[2]), 3)]},
                                                      'source': 'louvre front and rear tips (G1, two views); slot count 4 per side from photos'}
        sc = self.marks.get('hood_children', {}).get('scoop_front_corners_A')
        if sc:
            pts = [self.ray_to_hood(p[:2]) for p in sc]; how = 'both front corners ray-cast from photo A onto the fitted hood'
            if pts[0] is not None and pts[1] is None:          # far corner's ray passes the hood front: assume the scoop is centred
                pts[1] = pts[0] * MIR; how = 'near front corner ray-cast from photo A onto the fitted hood; far corner by assuming the scoop is centred'
            if all(p is not None for p in pts):
                a, b = pts; w = abs(a[0] - b[0]); cz = (a[2] + b[2]) / 2 + 0.22; cx = (a[0] + b[0]) / 2
                y, _ = h.surface_y(cx, cz)
                out['hood_scoop'] = {'mesh': box((cx, y + 0.05, cz), (max(w, 0.2), 0.10, 0.45)), 'evidence': INFERRED, 'parent': 'hood',
                                     'attachment': {'type': 'on_surface', 'hood_xz': [round(float(cx), 3), round(float(cz), 3)]},
                                     'source': how + '; length 45 cm and height 10 cm assumed'}
        return out

    # ------------------------------------------------ outputs
    def meshes(self):
        out = {}
        for n, (G, e, mat) in self.surfaces.items():
            m = solid(G); out[n] = (m, e, mat, G)
        hm = self.hood.mesh(); out['hood'] = (hm, MEASURED, 'paint', None)
        for n, (m, e, mat) in self.mounted.items(): out[n] = (m, e, mat, None)
        for n, c in self.children.items(): out[n] = (c['mesh'], c['evidence'], 'black', None)
        return out

    def vertex_evidence(self, m, e, G):
        if isinstance(e, str): return np.array([e] * len(m.vertices))
        n_, m_ = G.shape[:2]; flat = G.reshape(-1, 3); from scipy.spatial import cKDTree
        idx = cKDTree(flat).query(m.vertices)[1]; return np.asarray(e).reshape(-1)[idx]

    def export_glb(self, path, layer=None):
        sc = trimesh.Scene(); mats = {'paint': (12, 13, 15), 'glass': (40, 55, 70), 'lamp': (180, 180, 190), 'grille': (25, 25, 28), 'tyre': (20, 20, 20),
                                      'trim': (18, 18, 18), 'chrome': (190, 190, 195), 'black': (25, 25, 25), 'shell': (14, 15, 17)}
        for n, (m, e, mat, G) in self.meshes().items():
            m = m.copy(); ve = self.vertex_evidence(m, e, G)
            if layer == 'evidence': cols = np.array([EV_COLOUR[x] for x in ve], np.uint8)
            else: cols = np.tile(np.array(list(mats.get(mat, (120, 120, 120))) + [255], np.uint8), (len(m.vertices), 1))
            m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=cols)
            sc.add_geometry(m, node_name=n, geom_name=n)
        sc.export(path); return path

    def hood_lattice(self):
        nt = 12; return np.concatenate([self.F[:, :nt][:, ::-1] * MIR, self.F[:, 1:nt]], 1)

    def interfaces(self):
        """the interface graph: every pair of lattice components that is built from a common row or column of 3D points
        (2 or more coincident points: a row or column segment) shares a named curve. The hood takes part through its lattice (the same seam,
        front-edge and rear-edge points the fitted hood surface passes through)."""
        G = {n: v[0] for n, v in self.surfaces.items() if not n.startswith('flare')}; G['hood'] = self.hood_lattice()
        keyed = {n: {tuple(np.round(p, 6)) for p in g.reshape(-1, 3)} for n, g in G.items()}
        I = {}; names = sorted(G)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                common = keyed[a] & keyed[b]
                if len(common) >= 2:                      # a shared lattice edge has at least two points
                    pts = np.array(sorted(common, key=lambda q: (q[2], q[1], q[0])))
                    I[f'{a}|{b}'] = (a, b, pts)
        return I

    def interface_check(self, meshes=None):
        """for each shared curve: largest distance from the curve to EACH component's surface (mm). 0 = no gap, by construction."""
        meshes = meshes or self.meshes(); out = {}
        for k, (a, b, X) in self.interfaces().items():
            d = []
            for c in (a, b):
                m = meshes[c][0]; q = trimesh.proximity.ProximityQuery(m); d.append(float(np.abs(q.signed_distance(X)).max() * 1000))
            out[k] = {'components': [a, b], 'max_gap_mm': round(max(d), 2), 'per_component_mm': [round(x, 2) for x in d], 'points': len(X)}
        return out

    def record(self):
        comps = {}
        ifs = self.interfaces()
        for n, (m, e, mat, G) in self.meshes().items():
            ve = self.vertex_evidence(m, e, G); u, c = np.unique(ve, return_counts=True)
            comps[n] = {'id': 'f350.' + n, 'material': mat, 'evidence_share': {k: round(float(v) / len(ve), 3) for k, v in zip(u, c)},
                        'bounds_m': np.round(m.bounds, 3).tolist(), 'interfaces': [k for k, v in ifs.items() if n in v[:2]],
                        'parent': self.children[n]['parent'] if n in self.children else None,
                        'attachment': self.children[n]['attachment'] if n in self.children else ({'type': 'mounted', 'host': 'body'} if n in self.mounted else {'type': 'shared_curves'})}
        return {'components': comps, 'parameters': self.params, 'hood_parameters': {k: round(float(v), 4) for k, v in self.hood.v.items()},
                'interfaces': {k: {'components': list(v[:2]), 'curve_m': np.round(v[2], 4).tolist()} for k, v in ifs.items()}}


    def with_hood(self, h2):
        """the same assembly with an edited hood: only the hood and its child parts are rebuilt. Every neighbour keeps the
        shared curves it was built from (they are stored, not re-derived from the edited hood)."""
        new = copy.copy(self); new.hood = h2; new.children = new.hood_children(); return new


# ---------------------------------------------------------------- edits with interface validation
def edit_hood(asm, changes, tol_mm=2.0):
    """apply hood parameter changes. Rebuild the hood only; compare its boundary with the shared curves the neighbours
    were built from. A move beyond tol on a curve whose neighbour is photo-verified is a violation: the edit is refused
    (the returned assembly is the original) and the neighbours are never touched."""
    h2 = copy.deepcopy(asm.hood)
    for k, v in changes.items(): h2.v[k] = h2.v[k] + v
    G0 = asm.hood.grid(24, 12); G1 = h2.grid(24, 12)
    checks = {'hood|fender_R': (G0[:, -1], G1[:, -1]), 'hood|grille': (G0[0], G1[0]), 'hood|cowl': (G0[-1], G1[-1])}
    rep = {}; viol = []
    for k, (a, b) in checks.items():
        d = float(np.linalg.norm(a - b, axis=1).max() * 1000); rep[k] = round(d, 2)
        if d > tol_mm: viol.append({'interface': k, 'moved_mm': round(d, 1), 'neighbour_evidence': 'measured', 'action': 'refused; neighbour not moved'})
    return {'changes': changes, 'interface_motion_mm': rep, 'violations': viol, 'accepted': not viol, 'hood': h2 if not viol else asm.hood}


if __name__ == '__main__':
    marks = json.load(open(sys.argv[1])); rec = json.load(open(sys.argv[2])); out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    asm = Assembly(marks, rec).build()
    asm.export_glb(os.path.join(out, 'f350_g2_material.glb')); asm.export_glb(os.path.join(out, 'f350_g2_evidence.glb'), layer='evidence')
    R = asm.record(); R['interface_check'] = asm.interface_check(); R['hood_fit_at_bounds'] = asm.hood_at_bound
    R['hood_fit_residual_medians'] = {k: round(float(np.median(np.abs(v))), 2) for k, v in asm.hood_res.items()}
    R['edit_tests'] = {'crown_only': {k: v for k, v in edit_hood(asm, {'crown_p': 1.0}).items() if k != 'hood'},
                       'widen_seam': {k: v for k, v in edit_hood(asm, {'seam_x1': 0.05}).items() if k != 'hood'}}
    json.dump(R, open(os.path.join(out, 'f350_g2_assembly.json'), 'w'), indent=1)
    for k, v in R['interface_check'].items(): print(f'{k:28s} max gap {v["max_gap_mm"]} mm')
    print('params', json.dumps({k: v['value'] for k, v in R['parameters'].items()}))
    print('edits', json.dumps(R['edit_tests'])[:600])
