"""Verify assembly dimensions, editable tiers and real slot clearances after GLB import."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ASSET_ID = 'furniture-shelf-boltless-five-tier-36x18x72'
WIDTH, DEPTH, HEIGHT = 0.9144, 0.4572, 1.8288
PITCH, SLOT_START = 0.0381, 0.048
LAYOUT = (2, 12, 23, 34, 45)
TOL = 0.00001


def close(a, b):
    return math.isclose(a, b, abs_tol=TOL)


def artifact(path):
    return {'sha256': sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}


def coords(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def measure_glb(path, slot_detail):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=True)
    by_name = bpy.context.scene.objects
    props = [o for o in by_name if o.type == 'MESH']
    P = [p for obj in props for p in coords(obj)]
    ext = [max(p[i] for p in P) - min(p[i] for p in P) for i in range(3)]
    assert all(close(a, b) for a, b in zip(ext, (WIDTH, DEPTH, HEIGHT))), ext
    assert close(min(p.z for p in P), 0)
    count = 0
    for obj in props:
        mesh = obj.data
        mesh.calc_loop_triangles()
        count += len(mesh.loop_triangles)
        assert all(t.area > 1e-9 for t in mesh.loop_triangles), f'degenerate face in {obj.name}'
        assert len(mesh.uv_layers) == 1
        welded = bmesh.new()
        welded.from_mesh(mesh)
        bmesh.ops.remove_doubles(welded, verts=welded.verts[:], dist=1e-6)
        assert all(e.is_manifold and e.is_contiguous for e in welded.edges), f'open or misoriented {obj.name}'
        assert welded.calc_volume(signed=True) > 0
        welded.free()
    upright = by_name['upright_1']
    assert all(by_name[f'upright_{i}'].data == upright.data for i in range(2, 5))
    axes = [(Vector((0.022, -0.01, 0)), Vector((0, 1, 0))),
            (Vector((-0.01, 0.022, 0)), Vector((1, 0, 0)))]
    if slot_detail:
        for slot in range(46):
            for start, direction in axes:
                start.z = SLOT_START + slot * PITCH
                assert not upright.ray_cast(start, direction)[0], f'slot {slot} occluded'
                start.z += PITCH / 2
                assert upright.ray_cast(start, direction)[0]
    for number, slot in enumerate(LAYOUT, 1):
        tier = by_name[f'shelf_{number}']
        deck = by_name[f'deck_{number}']
        rails = [by_name[f'rail_{number}_{side}'] for side in ('front', 'rear', 'left', 'right')]
        assert len(tier.children) == (9 if slot_detail else 5)
        assert tier['slot_index'] == slot and close(tier['slot_pitch_m'], PITCH)
        assert all(o.parent == tier for o in [deck, *rails])
        base = min(p.z for p in coords(deck))
        assert close(base, SLOT_START + slot * PITCH)
        assert all(close(max(p.z for p in coords(r)), base) for r in rails)
    tier = by_name['shelf_3']
    unrelated = by_name['deck_4'].matrix_world.copy()
    old = min(p.z for p in coords(by_name['deck_3']))
    tier.location.z += 2 * PITCH
    bpy.context.view_layer.update()
    deck = by_name['deck_3']
    assert close(min(p.z for p in coords(deck)) - old, 2 * PITCH)
    assert by_name['deck_4'].matrix_world == unrelated
    if slot_detail:
        front_tab = by_name['slot_tab_3_0']
        local = [upright.matrix_world.inverted() @ v for v in coords(front_tab)]
        target = SLOT_START + (LAYOUT[2] + 2) * PITCH
        assert all(abs(p.x - 0.022) < 0.0042 and abs(p.z - target) < 0.0055 for p in local)
        assert all(-TOL <= p.y <= 0.0026 + TOL for p in local)
    assert close(max(p.z for p in coords(by_name['rail_3_left'])), min(p.z for p in coords(deck)))
    board = deck.data.materials[0].node_tree
    (img,) = [n.image for n in board.nodes if n.type == 'TEX_IMAGE']
    assert img.packed_file and img.size[:] == (256, 256)
    return {**artifact(path), 'blender_import': True, 'dimensions_m_wdh': [round(v, 6) for v in ext],
            'mesh_parts': len(props), 'all_parts_closed_outward_and_uv_mapped': True, 'triangles': count,
            'movable_shelf_groups': 5, 'tested_shelf_shift_m': 2 * PITCH, 'deck_support_contacts': 4,
            'tested_slot_rows': 46 if slot_detail else 0, 'packed_particleboard_texture': True}


def main():
    build, report = map(Path, sys.argv[sys.argv.index('--') + 1:])
    directory = build.resolve() / ASSET_ID / 'v1'
    out = {f'lod{n}': measure_glb(directory / f'lod{n}.glb', slot_detail=n == 0) for n in (0, 1)}
    assert out['lod1']['triangles'] < out['lod0']['triangles']
    master = directory / 'master.blend'
    bpy.ops.wm.open_mainfile(filepath=str(master))
    assert sum(o.name.startswith('shelf_') for o in bpy.context.scene.objects) == 5
    out['master'] = {**artifact(master), 'blender_open': True}
    report.write_text(json.dumps({'blender': bpy.app.version_string,'id': ASSET_ID,'artifacts': out}, indent=2) + '\n')
    print('PASS: two GLB imports, all post slot rows, editable tiers, and native master')


if __name__ == '__main__':
    main()
