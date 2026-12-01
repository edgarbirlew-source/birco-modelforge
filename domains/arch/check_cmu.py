"""Reimport each generated GLB and check the concrete masonry prototypes.

Run with blender -b -t 2 --python-exit-code 1 --python domains/arch/check_cmu.py
  -- CANDIDATES_DIRECTORY REPORT_JSON.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


MODELS = {
    'world-cmu-8x8x16-two-core': ((0.396875, 0.193675, 0.193675), 2),
    'world-cmu-4x8x16-solid': ((0.396875, 0.092075, 0.193675), 0),
}
M_TOL = 0.00001


def mesh_report(path, expected, core_count):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=True)
    (obj,) = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    mesh = obj.data
    mesh.calc_loop_triangles()
    assert all(tri.area > 1e-9 for tri in mesh.loop_triangles), f'{path}: degenerate triangle'
    coords = [obj.matrix_world @ v.co for v in mesh.vertices]
    minimum = [min(p[i] for p in coords) for i in range(3)]
    maximum = [max(p[i] for p in coords) for i in range(3)]
    dimensions = [a - b for a, b in zip(maximum, minimum)]
    assert all(math.isclose(a, b, abs_tol=M_TOL) for a, b in zip(dimensions, expected)), (path, dimensions)
    assert all(math.isclose(v, 0, abs_tol=M_TOL) for v in (minimum[2], obj.location.length))
    assert all(math.isclose(maximum[i] + minimum[i], 0, abs_tol=M_TOL) for i in (0, 1))
    assert len(mesh.uv_layers) == 1 and len(obj.material_slots) == 1
    uv = mesh.uv_layers[0].data
    for triangle in mesh.loop_triangles:
        a, b, c = [uv[i].uv for i in triangle.loops]
        assert abs((b - a).cross(c - a)) > 1e-9, f'{path}: collapsed UV triangle'
    tree = mesh.materials[0].node_tree
    images = [n.image for n in tree.nodes if n.type == 'TEX_IMAGE']
    assert len(images) == 3 and all(im.size[:] == (256, 256) and im.packed_file for im in images)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges), f'{path}: open, pinched, or reversed edge'
    volume = bm.calc_volume(signed=True)
    assert volume > 0, f'{path}: inverted geometry'
    euler = len(bm.verts) - len(bm.edges) + len(bm.faces)
    assert euler == 2 - 2 * core_count, (path, euler)
    seen = set()
    fringe = [next(iter(bm.verts))]
    while fringe:
        vertex = fringe.pop()
        if vertex not in seen:
            seen.add(vertex)
            fringe.extend(e.other_vert(vertex) for e in vertex.link_edges)
    assert len(seen) == len(bm.verts), f'{path}: disconnected geometry'
    bm.free()
    inverse = obj.matrix_world.inverted()
    for x, through in ((0, False), (-0.10, bool(core_count)), (0.10, bool(core_count))):
        top = inverse @ Vector((x, 0, 0.28))
        down = inverse.to_3x3() @ Vector((0, 0, -1))
        assert obj.ray_cast(top, down)[0] != through, f'{path}: core or web occluded incorrectly at x={x}'
    assert math.isclose(obj['modular_pitch_x_m'], 0.4064, abs_tol=M_TOL)
    assert math.isclose(obj['modular_pitch_up_m'], 0.2032, abs_tol=M_TOL)
    return {
        'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'bytes': path.stat().st_size,
        'dimensions_m_lwh': [round(v, 8) for v in dimensions],
        'triangles': len(mesh.loop_triangles),
        'closed_connected': True,
        'signed_volume_m3': round(volume, 8),
        'through_cores': core_count,
        'uv_and_embedded_pbr_maps': True,
        'blender_import': True,
        'origin': 'bottom centre',
    }


def main():
    inputs, report = map(Path, sys.argv[sys.argv.index('--') + 1:])
    results = {}
    for asset_id, (dimensions, core_count) in MODELS.items():
        directory = inputs.resolve() / asset_id / 'v1'
        lods = {f'lod{lod}': mesh_report(directory / f'lod{lod}.glb', dimensions, core_count) for lod in (0, 1)}
        assert lods['lod1']['triangles'] < lods['lod0']['triangles']
        master = directory / 'master.blend'
        bpy.ops.wm.open_mainfile(filepath=str(master))
        (obj,) = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        assert obj['asset_id'] == asset_id
        lods['master'] = {'sha256': hashlib.sha256(master.read_bytes()).hexdigest(), 'bytes': master.stat().st_size,
                          'blender_open': True}
        results[asset_id] = lods
    report.write_text(json.dumps({'blender': bpy.app.version_string, 'models': results}, indent=2) + '\n')
    print('PASS: 4 GLB round trips and 2 native masters')


if __name__ == '__main__':
    main()
