"""Build reusable CMU prototypes with the ModelForge Blender worker.

Run with blender -b -t 2 --python domains/arch/build_cmu.py -- OUTPUT_DIRECTORY.
Dimensions are specified manufacturer sizes. The hollow unit uses the
straight-sided core layout in CMHA's Figure 1B.3. Edge softening and concrete
texture are visualization choices. The asset is for visual use.
"""
import argparse
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'recon' / 'pony'))
import blib

INCH = 0.0254
TEXTURE_SIZE = 256
TEXTURE_REPEAT_M = INCH * 8
HEIGHT = 7.625 * INCH
LENGTH = 15.625 * INCH
RECIPES = {
    'world-cmu-8x8x16-two-core': (7.625 * INCH, True),
    'world-cmu-4x8x16-solid': (3.625 * INCH, False),
}


def rgba_image(name, rgb, colorspace):
    image = bpy.data.images.new(name, TEXTURE_SIZE, TEXTURE_SIZE, alpha=False)
    image.colorspace_settings.name = colorspace
    rgba = np.ones((*rgb.shape[:2], 4), dtype=np.float32)
    rgba[..., :3] = rgb
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    return image


def noise_grid(rng, cells):
    """Periodic smooth value noise, so repeat wrapping gives no texture seam."""
    pixels = np.arange(TEXTURE_SIZE) * cells / TEXTURE_SIZE
    lo = pixels.astype(int)
    hi = (lo + 1) % cells
    t = pixels - lo
    t = t * t * (3 - 2 * t)
    grid = rng.standard_normal((cells, cells))
    bottom = grid[lo[:, None], lo] * (1 - t) + grid[lo[:, None], hi] * t
    top = grid[hi[:, None], lo] * (1 - t) + grid[hi[:, None], hi] * t
    return bottom * (1 - t[:, None]) + top * t[:, None]


def concrete():
    material = blib.mat('Gray cast concrete', (0.32, 0.31, 0.30), rough=0.88)
    rng = np.random.default_rng(37586)
    coarse = noise_grid(rng, 11)
    grain = noise_grid(rng, 108)
    fine = noise_grid(rng, 179)
    pits = np.maximum(0, -grain - 0.95)
    light = 0.59 + 0.018 * coarse + 0.028 * grain + 0.027 * fine - 0.13 * pits
    color = np.clip(light[..., None] + np.array([0.012, 0.001, -0.016]), 0.10, 0.85)
    roughness = np.clip(0.87 + 0.026 * coarse + 0.045 * pits, 0.76, 0.98)
    height = (0.010 * coarse + 0.047 * grain + 0.032 * fine - 0.13 * pits)
    normal = np.stack([
        (np.roll(height, 1, axis=1) - np.roll(height, -1, axis=1)) * 1.65,
        (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * 1.65,
        np.ones_like(height),
    ], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1)[..., None]
    maps = (
        ('Concrete Base Color', color, 'sRGB', 'Base Color'),
        ('Concrete Roughness', roughness[..., None], 'Non-Color', 'Roughness'),
        ('Concrete Normal', normal * 0.5 + 0.5, 'Non-Color', 'Normal'),
    )
    tree = material.node_tree
    shader = tree.nodes['Principled BSDF']
    for index, (name, pixels, colorspace, target) in enumerate(maps):
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = rgba_image(name, pixels, colorspace)
        node.location = (-590, 260 - 285 * index)
        node.extension = 'REPEAT'
        if target == 'Normal':
            tangent = tree.nodes.new('ShaderNodeNormalMap')
            tree.links.new(node.outputs['Color'], tangent.inputs['Color'])
            tree.links.new(tangent.outputs['Normal'], shader.inputs[target])
        else:
            tree.links.new(node.outputs['Color'], shader.inputs[target])
    return material


def box(name, center, size, materials=()):
    mesh = bmesh.new()
    blib.box(mesh, center, tuple(v / 2 for v in size))
    return blib.obj(name, mesh, list(materials), smooth=False)


def apply(obj, modifier):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def hollow_block(name, width, material):
    # A shell-and-web layout in plan. Shared grid edges ensure the top and
    # bottom surfaces meet all four sides of both through cores.
    face_shell = 1.25 * INCH
    end_shell = 1.25 * INCH
    half_web = 0.5 * INCH
    xs = (-LENGTH / 2, -LENGTH / 2 + end_shell, -half_web, half_web, LENGTH / 2 - end_shell, LENGTH / 2)
    ys = (-width / 2, -width / 2 + face_shell, width / 2 - face_shell, width / 2)
    mesh = bmesh.new()
    vertices = {(i, j, k): mesh.verts.new((x, y, z))
                for i, x in enumerate(xs) for j, y in enumerate(ys)
                for k, z in enumerate((0, HEIGHT))}
    boundary = set()
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if i in (1, 3) and j == 1:
                continue
            corners = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            mesh.faces.new([vertices[(*corner, 1)] for corner in corners])
            mesh.faces.new([vertices[(*corner, 0)] for corner in reversed(corners)])
            for a, b in zip(corners, (*corners[1:], corners[0])):
                if (b, a) in boundary:
                    boundary.remove((b, a))
                else:
                    boundary.add((a, b))
    for a, b in sorted(boundary):
        mesh.faces.new([vertices[(*b, 1)], vertices[(*a, 1)], vertices[(*a, 0)], vertices[(*b, 0)]])
    return blib.obj(name, mesh, [material], smooth=False)


def split_long_bevel_edges(obj):
    """Keep long chamfers from tessellating as one stretched triangle strip."""
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    bmesh.ops.triangulate(mesh, faces=mesh.faces[:])
    longest = 0.23 * LENGTH  # Leave room for the diagonal of a tessellated face.
    while True:
        thin_faces = set()
        for face in mesh.faces:
            length = max(e.calc_length() for e in face.edges)
            if length > longest and face.calc_area() / (length * length) < 0.025:
                thin_faces.add(face)
        edges = [e for e in mesh.edges if e.calc_length() > longest
                 and any(face in thin_faces for face in e.link_faces)]
        if not edges:
            break
        bmesh.ops.subdivide_edges(mesh, edges=edges, cuts=1, use_grid_fill=True)
        remaining = [f for f in mesh.faces if len(f.verts) > 3]
        if remaining:
            bmesh.ops.triangulate(mesh, faces=remaining)
    mesh.to_mesh(obj.data)
    mesh.free()


def build(asset_id, width, hollow, lod):
    material = concrete()
    name = f'{asset_id}__lod{lod}__block'
    if hollow:
        obj = hollow_block(name, width, material)
    else:
        obj = box(name, (0, 0, HEIGHT / 2), (LENGTH, width, HEIGHT), (material,))
    if lod == 0:
        bevel = obj.modifiers.new('Cast edge softening', 'BEVEL')
        bevel.width = 0.0014
        bevel.segments = 3
        bevel.limit_method = 'ANGLE'
        bevel.angle_limit = math.radians(35)
        apply(obj, bevel)
        split_long_bevel_edges(obj)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        weighted = obj.modifiers.new('Face-weighted normals', 'WEIGHTED_NORMAL')
        weighted.keep_sharp = True
        apply(obj, weighted)
    uv = obj.data.uv_layers.new(name='Concrete metres')
    for face in obj.data.polygons:
        normal = face.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        # Keep each projection right-handed as viewed from the outward normal.
        u_axis, v_axis = ((1, 2), (2, 0), (0, 1))[axis]
        sign = 1 if normal[axis] >= 0 else -1
        for index in face.loop_indices:
            position = obj.data.vertices[obj.data.loops[index].vertex_index].co
            uv.data[index].uv = (
                sign * position[u_axis] / TEXTURE_REPEAT_M,
                position[v_axis] / TEXTURE_REPEAT_M,
            )
    obj['asset_id'] = asset_id
    obj['length_m'] = LENGTH
    obj['width_m'] = width
    obj['height_m'] = HEIGHT
    obj['modular_pitch_x_m'] = 16 * INCH
    obj['modular_pitch_up_m'] = 8 * INCH
    obj['modular_pitch_width_m'] = round(width / INCH + 0.375) * INCH
    obj['reference_basis'] = 'Published specified dimensions; visualization edge finish'
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = args.output.resolve()
    for asset_id in RECIPES:
        destination = out / asset_id / 'v1'
        if destination.exists():
            parser.error(f'version already exists at {destination}; use a new build directory')
    for asset_id, (width, hollow) in RECIPES.items():
        destination = out / asset_id / 'v1'
        destination.mkdir(parents=True, exist_ok=True)
        for lod in (0, 1):
            blib.setup()
            units = bpy.context.scene.unit_settings
            units.system = 'METRIC'
            units.length_unit = 'METERS'
            obj = build(asset_id, width, hollow, lod)
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            if lod == 0:
                bpy.ops.wm.save_as_mainfile(filepath=str(destination / 'master.blend'), compress=True)
            blib.export(str(destination / f'lod{lod}.glb'), tangents=True)


if __name__ == '__main__':
    main()
