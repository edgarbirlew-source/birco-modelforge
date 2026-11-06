"""Owner input ("enthusiast mode"): the owner enters or corrects specs and the model is rebuilt to them.

Their numbers win over the template. Every value in the merged spec records where it came from ('owner' or
'template'), and the measurement gate checks the built model against the merged spec.

Spec JSON (all optional; inches unless stated):
  {"length": 164.5, "width": 70.0, "height": 40.5, "wheelbase": 95.0, "track_front": 57.5, "track_rear": 58.5,
   "ride_height_change": 0.0,                         # + raises the body on its wheels (in)
   "tyre_front": {"od": 25.0, "width": 8.5, "rim_d": 15.0}, "tyre_rear": {"od": 26.5, "width": 10.5, "rim_d": 15.0},
   "paint": {"code": "gulf_livery"} | {"hex": "#7fb8de", "metallic": false, "name": "..."},
   "mods": ["free text, recorded"]}

Rebuild: the template body is built from its GT40 cross-sections, then mapped piecewise-linearly so the axles land on
the owner's wheelbase (overhangs share the remaining length in the template ratio), the width and height scale to
the owner's numbers, the body is raised by the ride-height change, and the wheels are rebuilt at the owner's track
and tyre sizes. Arch openings follow the wheel centres.
"""
import json, copy
import numpy as np
from . import wheels as WH
from .body import WB, TRACK_F, TRACK_R

TEMPLATE = {'length': 164.5, 'width': 70.0, 'height': 40.5, 'wheelbase': WB, 'track_front': TRACK_F, 'track_rear': TRACK_R,
            'ride_height_change': 0.0, 'tyre_front': dict(WH.TYRES['front']), 'tyre_rear': dict(WH.TYRES['rear']),
            'paint': {'code': 'gulf_livery'}, 'mods': []}
X_TAIL, X_NOSE = -79.6, 84.9            # template body ends (in)

# paint codes: sRGB colour and whether the paint has metallic flake. 'gulf_livery' takes its colours from the photos.
PAINT_CODES = {
    'gulf_livery':        {'name': 'Gulf livery (powder blue + orange), solid', 'hex': None, 'metallic': False},
    'gulf_blue_solid':    {'name': 'Gulf powder blue, solid', 'hex': '#69b3db', 'metallic': False},
    'ford_ss_blue':       {'name': 'Shelby / Ford Guardsman-style blue, solid', 'hex': '#1d3f8c', 'metallic': False},
    'ford_gt_heritage_red': {'name': 'Ford heritage red, solid', 'hex': '#b3121b', 'metallic': False},
    'ford_liquid_blue_metallic': {'name': 'Liquid blue metallic', 'hex': '#1e4fa8', 'metallic': True},
    'silver_metallic':    {'name': 'Silver metallic', 'hex': '#b9bcc0', 'metallic': True},
    'black_solid':        {'name': 'Black, solid', 'hex': '#141416', 'metallic': False},
}


def merge(owner=None):
    """Template + owner values; returns (spec, provenance)."""
    owner = owner or {}; spec = copy.deepcopy(TEMPLATE); prov = {k: 'template' for k in TEMPLATE}
    for k, v in owner.items():
        if k not in TEMPLATE: continue
        if isinstance(v, dict) and isinstance(spec[k], dict) and k != 'paint':
            spec[k].update({kk: float(vv) for kk, vv in v.items() if kk in spec[k]})
        elif k == 'paint': spec[k] = dict(v)
        elif k == 'mods': spec[k] = list(v)
        else: spec[k] = float(v)
        prov[k] = 'owner'
    p = spec['paint']
    if p.get('code') in PAINT_CODES: p = {**PAINT_CODES[p['code']], **{kk: vv for kk, vv in p.items() if kk != 'code'}, 'code': p['code']}
    spec['paint'] = p
    return spec, prov


def wheel_specs(spec):
    out = {}
    for name, ax, x in (('front', 'F', spec['wheelbase'] / 2), ('rear', 'R', -spec['wheelbase'] / 2)):
        t = spec['tyre_' + name]; tr = spec['track_front'] if name == 'front' else spec['track_rear']
        for side, sy in (('L', 1), ('R', -1)):
            out[ax + side] = dict(center=np.array([x, sy * tr / 2, t['od'] / 2]), outward=sy, **t)
    return out


def template_wheel_specs_for(spec):
    """Wheel specs in the TEMPLATE frame (for building the body before the warp): the owner's tyre sizes and track,
    mapped back to the template wheelbase/height so the arches are cut for the owner's wheels."""
    W = wheel_specs(spec); kz, dz = z_map(spec); ky = spec['width'] / TEMPLATE['width']; out = {}
    for k, sp in W.items():
        c = sp['center'].copy(); c[0] = np.sign(c[0]) * TEMPLATE['wheelbase'] / 2; c[1] = c[1] / ky; c[2] = (c[2] - dz) / kz
        out[k] = {**sp, 'center': c, 'od': sp['od'] / kz}
    return out


def x_map(spec):
    """Piecewise-linear x map (template -> owner): axles to +-WB/2, overhangs scaled to share the rest of the length."""
    wb0, wb = TEMPLATE['wheelbase'], spec['wheelbase']
    ro0, fo0 = -TEMPLATE['wheelbase'] / 2 - X_TAIL, X_NOSE - TEMPLATE['wheelbase'] / 2
    k_oh = (spec['length'] - wb) / (ro0 + fo0)
    xs0 = np.array([X_TAIL - 10, X_TAIL, -wb0 / 2, wb0 / 2, X_NOSE, X_NOSE + 10])
    xs1 = np.array([-wb / 2 - ro0 * k_oh - 10 * k_oh, -wb / 2 - ro0 * k_oh, -wb / 2, wb / 2, wb / 2 + fo0 * k_oh, wb / 2 + fo0 * k_oh + 10 * k_oh])
    return xs0, xs1


def z_map(spec):
    dz = spec['ride_height_change']; kz = (spec['height'] - dz) / TEMPLATE['height']
    return kz, dz


def warp(spec):
    """Return f(P, N) -> (P', N') mapping template-frame points and normals to the owner's car."""
    xs0, xs1 = x_map(spec); kz, dz = z_map(spec); ky = spec['width'] / TEMPLATE['width']
    slope = np.diff(xs1) / np.diff(xs0)
    def f(P, N=None):
        P = np.asarray(P, float); x = P[:, 0]
        i = np.clip(np.searchsorted(xs0, x) - 1, 0, len(slope) - 1); kx = slope[i]
        Q = np.c_[xs1[i] + (x - xs0[i]) * kx, P[:, 1] * ky, P[:, 2] * kz + dz]
        if N is None: return Q
        M = np.c_[N[:, 0] / kx, N[:, 1] / ky, N[:, 2] / kz]; ln = np.linalg.norm(M, axis=1, keepdims=True)
        M = np.where(ln > 1e-9, M / np.maximum(ln, 1e-9), np.asarray(N, float))       # degenerate normals stay as they were (no NaN)
        return Q, M
    f.identity = bool(np.allclose(xs0, xs1) and ky == 1 and kz == 1 and dz == 0)
    return f


def load(path):
    return json.load(open(path)) if path else {}
