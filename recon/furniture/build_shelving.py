"""Produce editable five-tier shelving with the ModelForge Blender worker."""
import argparse
from math import ceil, radians
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pony'))
import blib

ASSET_ID = 'furniture-shelf-boltless-five-tier-36x18x72'
IN = 0.0254
WIDTH, DEPTH, HEIGHT = 36 * IN, 18 * IN, 72 * IN
PITCH = 1.5 * IN
BOARD = 0.625 * IN
SLOT_START = 0.048
LEGS = 0.035
STEEL = 0.0026
SLOTS = tuple(range(46))
LEVELS = (2, 12, 23, 34, 45)


def board_material():
    mat = blib.mat('Particleboard with clear matte sealer', (0.48, 0.34, 0.21), rough=0.74)
    seed = np.random.default_rng(88653)
    small = seed.normal(0, 0.25, (256, 256))
    flakes = (small + np.roll(small, 1, 0) + np.roll(small, -1, 0) + np.roll(small, 1, 1)) / 4
    flecks = np.maximum(0, np.abs(small) - 0.38) * 0.2
    var = flakes * 0.15 - flecks
    color = np.array([0.68, 0.55, 0.37]) + var[..., None] * np.array([1.1, 0.9, 0.65])
    pixels = np.ones((256, 256, 4), dtype=np.float32)
    pixels[..., :3] = np.clip(color, 0, 1)
    image = bpy.data.images.new('Particleboard original chip surface', 256, 256, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    tree = mat.node_tree
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    tree.links.new(node.outputs['Color'], tree.nodes['Principled BSDF'].inputs['Base Color'])
    return mat


def projection_uv(obj, density=0.15):
    uv = obj.data.uv_layers.new(name='Planar metres')
    for face in obj.data.polygons:
        normal = face.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        u, v = ((1, 2), (2, 0), (0, 1))[axis]
        sign = 1 if normal[axis] >= 0 else -1
        for i in face.loop_indices:
            position = obj.data.vertices[obj.data.loops[i].vertex_index].co
            uv.data[i].uv = (sign * position[u] / density, position[v] / density)


def solid_profile(name, outline, levels, material):
    mesh = bmesh.new()
    rings = [[mesh.verts.new((x, y, z)) for x, y in outline] for z in levels]
    mesh.faces.new(rings[0][::-1])
    for low, high in zip(rings, rings[1:]):
        for i in range(len(low)):
            j = (i + 1) % len(low)
            mesh.faces.new((low[i], low[j], high[j], high[i]))
    mesh.faces.new(rings[-1])
    return blib.obj(name, mesh, [material], smooth=False)


def apply(obj, modifier):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def angle_post(material, lod):
    outline = [(0, 0), (LEGS, 0), (LEGS, STEEL), (STEEL, STEEL), (STEEL, LEGS), (0, LEGS)]
    sections = ceil(HEIGHT / 0.28)
    post = solid_profile('upright base', outline, [HEIGHT * i / sections for i in range(sections + 1)], material)
    if lod == 0:
        cutter_mesh = bmesh.new()
        for slot in SLOTS:
            z = SLOT_START + slot * PITCH
            blib.box(cutter_mesh, (0.022, STEEL / 2, z), (0.0042, 0.004, 0.0055))
            blib.box(cutter_mesh, (STEEL / 2, 0.022, z), (0.004, 0.0042, 0.0055))
        cutter = blib.obj('upright cutters', cutter_mesh, [], smooth=False)
        modifier = post.modifiers.new('Steel adjustment slots', 'BOOLEAN')
        modifier.operation = 'DIFFERENCE'
        modifier.solver = 'EXACT'
        modifier.object = cutter
        apply(post, modifier)
        bpy.data.objects.remove(cutter, do_unlink=True)
    projection_uv(post)
    return post


def rectangle(width, depth, chamfer):
    x = width / 2
    y = depth / 2
    c = chamfer
    return [(-x+c, -y), (x-c, -y), (x, -y+c), (x, y-c), (x-c, y), (-x+c, y), (-x, y-c), (-x, -y+c)]


def beam(name, length, side, material, parent, rotate=False):
    # Model along the Z axis, then orient the materialized rail in plan.
    length_segments = ceil(length / 0.22)
    levels = [length * (i / length_segments - 0.5) for i in range(length_segments + 1)]
    obj = solid_profile(name, rectangle(0.024, 0.028, 0.0017), levels, material)
    obj.parent = parent
    if rotate:
        obj.location = (side, 0, -0.014)
        obj.rotation_euler.x = radians(90)
    else:
        obj.location = (0, side, -0.012)
        obj.rotation_euler.y = radians(90)
    projection_uv(obj)


def tessellate_deck(obj):
    # Split long deck edges so the narrow board sides do not export as slivers.
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    bmesh.ops.triangulate(mesh, faces=mesh.faces[:])
    while edges := [edge for edge in mesh.edges if edge.calc_length() > 0.42]:
        bmesh.ops.subdivide_edges(mesh, edges=edges, cuts=1, use_grid_fill=True)
        ngons = [face for face in mesh.faces if len(face.verts) > 3]
        bmesh.ops.triangulate(mesh, faces=ngons)
    mesh.to_mesh(obj.data)
    mesh.free()


def make_shelf(number, slot, board, steel, fastener, lod):
    shelf = bpy.data.objects.new(f'shelf_{number}', None)
    bpy.context.scene.collection.objects.link(shelf)
    shelf.location.z = SLOT_START + slot * PITCH
    shelf['slot_index'] = slot
    shelf['slot_pitch_m'] = PITCH
    shelf['slot_origin_above_floor_m'] = SLOT_START
    shelf['allowable_slot_indices'] = list(SLOTS)
    shelf['reconfiguration'] = 'Detach and attach at an unoccupied row'
    deck_outline = rectangle(WIDTH - 2 * STEEL, DEPTH - 2 * STEEL, LEGS)
    deck = solid_profile(f'deck_{number}', deck_outline, (0, BOARD), board)
    deck.parent = shelf
    tessellate_deck(deck)
    projection_uv(deck)
    for coordinate, suffix in ((-1, 'front'), (1, 'rear')):
        beam(f'rail_{number}_{suffix}', WIDTH - 2 * STEEL,
             coordinate * (DEPTH / 2 - 0.016), steel, shelf)
    for coordinate, suffix in ((-1, 'left'), (1, 'right')):
        beam(f'rail_{number}_{suffix}', DEPTH - 2 * STEEL,
             coordinate * (WIDTH / 2 - 0.016), steel, shelf, rotate=True)
    if lod == 0:
        anchors = ((-1, -1), (-1, 1), (1, -1), (1, 1))
        for i, (sx, sy) in enumerate(anchors):
            mesh = bmesh.new()
            x = sx * (WIDTH / 2 - 0.022)
            y = sy * (DEPTH / 2 - STEEL / 2)
            blib.box(mesh, (0, 0, 0), (0.0036, STEEL / 2, 0.0045))
            coupling = blib.obj(f'slot_tab_{number}_{i}', mesh, [fastener], smooth=False)
            coupling.parent = shelf
            coupling.location = (x, y, 0)
            projection_uv(coupling)


def build(lod):
    coat = blib.mat('Charcoal powder coat', (0.063, 0.072, 0.080), rough=0.48)
    hardware = blib.mat('Steel slot tabs', (0.30, 0.32, 0.34), metal=0.8, rough=0.41)
    board = board_material()
    post = angle_post(coat, lod)
    for i, (x, y, yaw) in enumerate(((-1, -1, 0), (1, -1, 90), (1, 1, 180), (-1, 1, 270))):
        obj = post if i == 0 else post.copy()
        if i:
            bpy.context.scene.collection.objects.link(obj)
        obj.name = f'upright_{i+1}'
        obj.location = (x * WIDTH / 2, y * DEPTH / 2, 0)
        obj.rotation_euler.z = radians(yaw)
    for i, slot in enumerate(LEVELS, 1):
        make_shelf(i, slot, board, coat, hardware, lod)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    version = args.out.resolve() / ASSET_ID / 'v1'
    if version.exists():
        parser.error(f'version already exists at {version}; use a new build directory')
    version.mkdir(parents=True)
    for lod in (0, 1):
        blib.setup()
        units = bpy.context.scene.unit_settings
        units.system = 'METRIC'
        units.length_unit = 'METERS'
        build(lod)
        if lod == 0:
            bpy.ops.wm.save_as_mainfile(filepath=str(version / 'master.blend'), compress=True)
        blib.export(str(version / f'lod{lod}.glb'))


if __name__ == '__main__':
    main()
