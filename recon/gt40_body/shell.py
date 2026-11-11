"""The AI/photo shell from the 8-angle run, rebuilt in the camera frame. Used only as a GUIDE for the curve body.

Carving is recon.photoset.run_gt40.carve (same settings as PR #51: full set, no mirroring). Two versions:
  hull_cam   - carved hull in the solved-camera frame (photo proportions, larger than spec)
  hull_spec  - the same hull scaled per axis to the accepted L/W/H about the axle midpoint and the ground, i.e. the
               delivered 'gt40_reconstruction.glb' shape in the camera frame. This is the silhouette target.
"""
import numpy as np, trimesh
from recon.photoset import run_gt40
from .views import IN, spec_m


def build(views, res=0.02):
    D = run_gt40.dims_m()
    occ, axes, seen = run_gt40.carve(views, D, res=res, mirror=False)
    m = run_gt40.to_mesh(occ, axes, res)
    return m, (occ, axes)


def to_spec(m):
    S = spec_m(); b = m.bounds; ext = b[1] - b[0]
    sc = np.array([S['L'] / ext[0], S['W'] / ext[1], S['H'] / b[1][2]])
    out = m.copy(); out.vertices = out.vertices * sc   # about x=0 (axle midpoint), y=0, ground z=0
    return out, sc
