"""Geometry and export regressions for the ModelForge first landscape pilot."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "evidence" / "landscape" / "pilot"
sys.path.insert(0, str(ROOT / "recon" / "landscape"))

from lsc_terrain_g1 import Mat, tile_mesh
from lsc_rocks_g1 import FORMATIONS, ROCKS
from sdf import mesh_sdf, sphere
from glbx import vertex_tangents
from tex import normal_map


def check_solid(vertices, faces):
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    mesh.merge_vertices(digits_vertex=6)
    assert mesh.is_watertight, "open or non-manifold edges"
    assert mesh.is_winding_consistent, "inconsistent face winding"
    assert mesh.body_count == 1, f"{mesh.body_count} disconnected shells"
    assert mesh.volume > 0, f"inverted surface with volume {mesh.volume}"
    assert mesh.nondegenerate_faces().all(), "degenerate faces"
    assert mesh.unique_faces().all(), "duplicate faces"
    return mesh


def run():
    # SDF faces must stay the same when the grid sampler changes chunk boundaries.
    random = np.random.default_rng(29)
    for asset_id, _, make, _, seed, *_ in ROCKS + FORMATIONS:
        evaluate, lo, hi, *_ = make(seed)
        points = random.uniform(lo, hi, (73, 3))
        expected = evaluate(points)
        actual = np.concatenate([evaluate(chunk) for chunk in np.array_split(points, 5)])
        np.testing.assert_allclose(actual, expected, atol=1e-10, err_msg=asset_id)
    vertices, faces = mesh_sdf(lambda p: sphere(p, (0, 0, 0), 0.5), [-0.6] * 3, [0.6] * 3, 0.06)
    check_solid(vertices, faces)
    # Include a depression deeper than the nominal skirt to catch intersecting or inverted walls.
    heights = np.linspace(0, 1, 64).reshape(8, 8)
    sample = Mat(heights, np.full((8, 8, 3), .5), .8, 2, .3)
    tile = tile_mesh("terrain", "sample", sample, 2, (0, 0, 0), n=8)
    check_solid(tile.P, tile.I.reshape(-1, 3))
    top_vertices = 9 * 9
    # V is measured down the glTF image, the same direction used for terrain height lookup.
    np.testing.assert_allclose(tile.UV[:top_vertices, 1], (tile.P[:top_vertices, 2] + 1) / 2)
    # A positive height slope along +V needs a negative bitangent component.
    normals = normal_map(heights, .3, 2)
    assert np.all(normals[1:-1, :, 1] < .5)
    tangent = vertex_tangents(tile)
    np.testing.assert_allclose(np.linalg.norm(tangent[:, :3], axis=1), 1, atol=1e-6)
    np.testing.assert_allclose((tangent[:, :3] * tile.N).sum(axis=1), 0, atol=1e-6)

    manifest = json.loads((PILOT / "manifest.json").read_text())
    report = {}
    for master in manifest["models"]:
        previous_triangles = None
        master_mesh = None
        for lod, asset in enumerate([master, *master.get("lower_lods", [])]):
            path = PILOT / asset["glb"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == asset["sha256"], path
            scene = trimesh.load(path, force="scene", process=False)
            assert len(scene.geometry) == 1 and len(scene.graph.nodes_geometry) == 1, path
            geometry, = scene.geometry.values()
            mesh = check_solid(geometry.vertices, geometry.faces)
            triangles = len(mesh.faces)
            assert triangles == asset["triangles"], f"{path}: triangle count mismatch"
            if previous_triangles is not None:
                assert triangles < previous_triangles, f"{path}: LOD did not reduce triangle count"
                np.testing.assert_allclose(mesh.extents, master_mesh.extents, rtol=.05, err_msg=str(path))
                np.testing.assert_allclose(mesh.volume, master_mesh.volume, rtol=.05, err_msg=str(path))
            else:
                master_mesh = mesh
            if "lod_triangles" in master:
                assert triangles <= (8000, 1200, 300)[lod], f"{path}: LOD exceeds budget"
            previous_triangles = triangles
            report[asset["id"]] = {
                "triangles": triangles,
                "volume_m3": round(mesh.volume, 6),
                "bounds_m": np.round(mesh.bounds, 6).tolist(),
                "connected_shells": mesh.body_count,
                "watertight": bool(mesh.is_watertight),
                "outward_winding": bool(mesh.is_winding_consistent and mesh.volume > 0),
            }
        if "seam_ratios" in master:
            assert max(master["seam_ratios"].values()) < 1.25, "texture border has a discontinuity"
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
