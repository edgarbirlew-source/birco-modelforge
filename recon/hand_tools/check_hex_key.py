"""Check the 6 mm ModelForge hex key after GLB reimport into Blender."""
from hashlib import sha256
import json
from math import cos, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


ASSET_ID = 'tool-hex-l-key-6mm-long'
TOL = 0.00001


def reimport(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=True)
    (tool,) = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    return tool


def check_drive(tool, axis, tip, engage, offset_a, offset_b):
    points = [v.co for v in tool.data.vertices]
    candidates = [p for p in points if engage(p[axis])]
    assert candidates
    # A representative 6.05 mm AF socket is a dimensional test fixture.
    normals = [(cos(k * pi / 3), sin(k * pi / 3)) for k in range(6)]
    dims = []
    for c, s in normals:
        engagement = max(c * (p[offset_a[0]] - offset_a[1]) + s * (p[offset_b[0]] - offset_b[1])
                         for p in candidates)
        assert engagement <= 0.003025, f'interference in socket at axis {axis}'
        assert abs(engagement - 0.003) < TOL, f'wrong wrench flats at axis {axis}'
        dims.append(round(2 * engagement, 8))
    assert min(abs(p[axis] - tip) for p in points) < TOL
    return dims


def report_glb(path):
    tool = reimport(path)
    mesh = tool.data
    mesh.calc_loop_triangles()
    coords = [v.co for v in mesh.vertices]
    dims = [max(p[i] for p in coords) - min(p[i] for p in coords) for i in range(3)]
    assert abs(dims[0] - 0.186) < TOL and abs(dims[1] - 0.038) < TOL
    assert all(t.area > 1e-9 for t in mesh.loop_triangles)
    assert len(mesh.uv_layers) == 1
    uv = mesh.uv_layers[0].data
    for triangle in mesh.loop_triangles:
        a, b, c = [uv[i].uv for i in triangle.loops]
        assert abs((b - a).cross(c - a)) > 1e-9
    tree = mesh.materials[0].node_tree
    (image,) = [n.image for n in tree.nodes if n.type == 'TEX_IMAGE']
    assert image.packed_file and image.size[:] == (128, 128)
    mat = tree.nodes['Principled BSDF']
    assert mat.inputs['Metallic'].default_value > 0.999
    assert abs(mat.inputs['Roughness'].default_value - 0.29) < 1e-5
    assert tool['asset_id'] == ASSET_ID
    anchors = [
        ('short_drive_tip_gltf_m', (0, 0, 0)), ('short_drive_axis_gltf', (0, 0, -1)),
        ('long_drive_tip_gltf_m', (0.183, 0, 0.035)), ('long_drive_axis_gltf', (1, 0, 0)),
        ('long_arm_grip_gltf_m', (0.107, 0, 0.035)),
    ]
    for key, expected in anchors:
        assert (Vector(tool[key]) - Vector(expected)).length < TOL
    short = check_drive(tool, axis=1, tip=0, engage=lambda y: y > -0.008,
                        offset_a=(0, 0), offset_b=(2, 0))
    long = check_drive(tool, axis=0, tip=0.183, engage=lambda x: x > 0.175,
                       offset_a=(1, -0.035), offset_b=(2, 0))
    welded = bmesh.new()
    welded.from_mesh(mesh)
    bmesh.ops.remove_doubles(welded, verts=welded.verts[:], dist=1e-6)
    assert all(e.is_manifold and e.is_contiguous for e in welded.edges)
    assert welded.calc_volume(signed=True) > 0
    chi = len(welded.verts) - len(welded.edges) + len(welded.faces)
    assert chi == 2
    welded.free()
    return {
        'sha256': sha256(path.read_bytes()).hexdigest(),
        'bytes': path.stat().st_size,
        'world_span_m_xyz_blender': [round(v, 8) for v in dims],
        'triangles': len(mesh.loop_triangles),
        'short_end_across_flats_m': short,
        'long_end_across_flats_m': long,
        'socket_fixture_across_flats_m': 0.00605,
        'maximum_test_engagement_m': 0.008,
        'insertion_and_grip_anchors_preserved_gltf': True,
        'watertight_outward_uvs_and_textured_pbr_metal': True,
        'blender_reimport': True,
    }


def main():
    root, output = map(Path, sys.argv[sys.argv.index('--') + 1:])
    directory = root.resolve() / ASSET_ID / 'v1'
    report = {f'lod{i}': report_glb(directory / f'lod{i}.glb') for i in (0, 1)}
    assert report['lod1']['triangles'] < report['lod0']['triangles']
    master = directory / 'master.blend'
    bpy.ops.wm.open_mainfile(filepath=str(master))
    assert len([o for o in bpy.context.scene.objects if o.type == 'MESH' and o['asset_id'] == ASSET_ID]) == 1
    report['master'] = {'sha256': sha256(master.read_bytes()).hexdigest(), 'bytes': master.stat().st_size, 'blender_open': True}
    output.write_text(json.dumps({'blender': bpy.app.version_string, 'id': ASSET_ID, 'artifacts': report}, indent=2) + '\n')
    print('PASS: 2 GLB reimports, 4 drive engagements, 1 native master')


if __name__ == '__main__':
    main()
