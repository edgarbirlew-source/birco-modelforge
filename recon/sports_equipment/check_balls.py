"""Blender round-trip regression checks for the sports-ball prototypes.

blender -b -t 2 --python-exit-code 1 --python recon/sports_equipment/check_balls.py -- BUILD_DIR REPORT_JSON
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


EXPECTED = {
    'sports-ball-tennis-type-2': (0.067, 0.0577),
    'sports-ball-table-tennis-40mm': (0.04, 0.0027),
}
METRE_TOL = 0.000002


def artifact(path):
    return {'sha256': sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}


def verify(path, diameter, mass):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=True)
    (obj,) = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    radius = diameter / 2
    assert obj['collider'] == 'sphere' and obj['physics_verified'] is False
    assert math.isclose(obj['collider_radius_m'], radius, abs_tol=METRE_TOL)
    assert math.isclose(obj['nominal_mass_kg'], mass, abs_tol=1e-8)
    assert obj.location.length < METRE_TOL
    mesh = obj.data
    mesh.calc_loop_triangles()
    assert all(tri.area > 1e-9 for tri in mesh.loop_triangles)
    assert all(math.isclose(v.co.length, radius, abs_tol=METRE_TOL) for v in mesh.vertices)
    assert all(math.isclose(v, diameter, abs_tol=METRE_TOL) for v in obj.dimensions)
    assert len(mesh.uv_layers) == 1 and len(mesh.materials) == 1
    uv = mesh.uv_layers[0].data
    for tri in mesh.loop_triangles:
        a, b, c = [uv[i].uv for i in tri.loops]
        assert abs((b - a).cross(c - a)) > 1e-9
    maps = [n.image for n in mesh.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE']
    assert len(maps) == 3 and all(im.packed_file and im.size[:] == (512, 256) for im in maps)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert len(bm.verts) - len(bm.edges) + len(bm.faces) == 2
    assert bm.calc_volume(signed=True) > 0
    bm.free()
    for index in range(3):
        for sign in (-1, 1):
            axis = Vector([sign if i == index else 0 for i in range(3)])
            hit, point, normal, _ = obj.ray_cast(axis * diameter, -axis)
            assert hit and math.isclose(point.length, radius, abs_tol=METRE_TOL) and normal.dot(axis) > 0.9
    return {
        **artifact(path),
        'diameter_m': diameter,
        'nominal_mass_kg': mass,
        'collider_radius_m': radius,
        'triangles': len(mesh.loop_triangles),
        'blender_import': True,
        'watertight': True,
        'uv_and_embedded_pbr_maps': True,
        'collider_matches_6_axis_surface_contacts': True,
    }


def main():
    build, report = map(Path, sys.argv[sys.argv.index('--') + 1:])
    results = {}
    for asset_id, (diameter, mass) in EXPECTED.items():
        version = build.resolve() / asset_id / 'v1'
        records = {f'lod{i}': verify(version / f'lod{i}.glb', diameter, mass) for i in (0, 1)}
        assert records['lod1']['triangles'] < records['lod0']['triangles']
        path = version / 'master.blend'
        bpy.ops.wm.open_mainfile(filepath=str(path))
        (obj,) = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        assert obj['asset_id'] == asset_id
        records['master'] = {**artifact(path), 'blender_open': True}
        results[asset_id] = records
    report.write_text(json.dumps({'blender': bpy.app.version_string, 'models': results}, indent=2) + '\n')
    print('PASS: 4 GLB round trips and 2 native masters')


if __name__ == '__main__':
    main()
