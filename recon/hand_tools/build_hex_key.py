"""Build a 6 mm metric hex L-key with the ModelForge Blender sweep and export tools."""
import argparse
from math import ceil, cos, pi, sin, sqrt
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pony'))
import blib

ASSET_ID = 'tool-hex-l-key-6mm-long'
ACROSS_FLATS = 0.006
SHORT_ARM = 0.038
LONG_ARM = 0.186
CENTERLINE_BEND_RADIUS = 0.009
TIP_CHAMFER = 0.0007
Y_ZERO = -(SHORT_ARM - ACROSS_FLATS / 2)
LONG_TIP_X = LONG_ARM - ACROSS_FLATS / 2


def hex_section(rounded):
    radius = ACROSS_FLATS / sqrt(3)
    corners = [Vector((radius * cos(pi / 6 + k * pi / 3), radius * sin(pi / 6 + k * pi / 3)))
               for k in range(6)]
    if not rounded:
        return corners
    return [corner.lerp(corners[(k + offset) % 6], 0.07)
            for k, corner in enumerate(corners) for offset in (-1, 1)]


def line_points(start, end, interval):
    a = Vector(start)
    b = Vector(end)
    steps = ceil((b - a).length / interval)
    return [a.lerp(b, i / steps) for i in range(steps + 1)]


def satin_nickel():
    material = blib.mat('Satin nickel on steel', (0.58, 0.57, 0.54), metal=1.0, rough=0.29)
    rng = np.random.default_rng(43213006)
    grain = rng.normal(0, 0.006, (128, 128))
    # A very shallow directional finish, tiled every 20 mm in UV space.
    grain = (grain + np.roll(grain, 1, axis=1) + np.roll(grain, -1, axis=1)) / 3
    grain += rng.normal(0, 0.011, (128, 1))
    pixels = np.ones((128, 128, 4), dtype=np.float32)
    pixels[..., :3] = np.array([0.74, 0.74, 0.72]) + grain[..., None]
    image = bpy.data.images.new('Satin nickel microfinish', 128, 128, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    tree = material.node_tree
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    tree.links.new(node.outputs['Color'], tree.nodes['Principled BSDF'].inputs['Base Color'])
    return material


def make_key(lod):
    radius = CENTERLINE_BEND_RADIUS
    section = hex_section(rounded=lod == 0)
    arc_steps = (18, 5)[lod]
    interval = (0.018, 0.034)[lod]
    short = line_points((0, -TIP_CHAMFER, 0), (0, radius + Y_ZERO, 0), interval)
    long = line_points((radius, Y_ZERO, 0), (LONG_TIP_X - TIP_CHAMFER, Y_ZERO, 0), interval)
    arc = [(radius + radius * cos(pi + i * pi / (2 * arc_steps)),
            radius + Y_ZERO + radius * sin(pi + i * pi / (2 * arc_steps)), 0)
           for i in range(1, arc_steps)]
    path = [(0, 0, 0), *short, *arc, *long, (LONG_TIP_X, Y_ZERO, 0)]

    def section_at(index):
        if index in (0, len(path) - 1):
            return [p * 0.82 for p in section]
        return section

    mesh = bmesh.new()
    blib.sweep(mesh, path, section_at, caps=True)
    bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces[:])
    material = satin_nickel()
    tool = blib.obj(f'{ASSET_ID}__lod{lod}__tool', mesh, [material], smooth=lod == 0, sharp=22)
    uv = tool.data.uv_layers.new(name='Tool surface metres')
    for face in tool.data.polygons:
        normal = face.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        u_axis, v_axis = ((1, 2), (2, 0), (0, 1))[axis]
        sign = 1 if normal[axis] >= 0 else -1
        for index in face.loop_indices:
            pos = tool.data.vertices[tool.data.loops[index].vertex_index].co
            uv.data[index].uv = (sign * pos[u_axis] / 0.02, pos[v_axis] / 0.02)

    # Socket snap points are documented in glTF Y-up. Blender applies the same
    # basis conversion to the actual placement of the keyed surface.
    tool['asset_id'] = ASSET_ID
    tool['drive_across_flats_m'] = ACROSS_FLATS
    tool['short_drive_tip_gltf_m'] = [0, 0, 0]
    tool['short_drive_axis_gltf'] = [0, 0, -1]
    tool['long_drive_tip_gltf_m'] = [LONG_TIP_X, 0, -Y_ZERO]
    tool['long_drive_axis_gltf'] = [1, 0, 0]
    tool['long_arm_grip_gltf_m'] = [0.107, 0, -Y_ZERO]
    return tool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    directory = args.output.resolve() / ASSET_ID / 'v1'
    if directory.exists():
        parser.error(f'version already exists at {directory}; use a new build directory')
    directory.mkdir(parents=True)
    for lod in (0, 1):
        blib.setup()
        units = bpy.context.scene.unit_settings
        units.system = 'METRIC'
        units.length_unit = 'METERS'
        tool = make_key(lod)
        tool.select_set(True)
        bpy.context.view_layer.objects.active = tool
        if lod == 0:
            bpy.ops.wm.save_as_mainfile(filepath=str(directory / 'master.blend'), compress=True)
        blib.export(str(directory / f'lod{lod}.glb'))


if __name__ == '__main__':
    main()
