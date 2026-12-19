"""Build regulation-scale sports-ball prototypes with the ModelForge Blender worker.

blender -b -t 2 --python-exit-code 1 --python recon/sports_equipment/build_balls.py -- OUTPUT
"""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pony'))
import blib

RECIPES = {
    'sports-ball-tennis-type-2': {'diameter_m': 0.067, 'mass_kg': 0.0577, 'finish': 'felt'},
    'sports-ball-table-tennis-40mm': {'diameter_m': 0.04, 'mass_kg': 0.0027, 'finish': 'plastic'},
}
TEXTURE_WIDTH = 512
TEXTURE_HEIGHT = 256


def image_node(tree, label, data, color_space, position):
    rgb = np.broadcast_to(data, (TEXTURE_HEIGHT, TEXTURE_WIDTH, 3))
    pixels = np.ones((TEXTURE_HEIGHT, TEXTURE_WIDTH, 4), dtype=np.float32)
    pixels[..., :3] = rgb
    image = bpy.data.images.new(label, TEXTURE_WIDTH, TEXTURE_HEIGHT, alpha=False)
    image.colorspace_settings.name = color_space
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.image = image
    texture.location = position
    return texture


def make_material(is_felt):
    rng = np.random.default_rng(6418 if is_felt else 2740)
    grain = rng.normal(0, 0.58, (TEXTURE_HEIGHT, TEXTURE_WIDTH))
    grain = 0.65 * grain + 0.35 * np.roll(grain, 1, axis=1)
    u, v = np.meshgrid((np.arange(TEXTURE_WIDTH) + 0.5) / TEXTURE_WIDTH,
                       (np.arange(TEXTURE_HEIGHT) + 0.5) / TEXTURE_HEIGHT)
    if is_felt:
        material = blib.mat('Yellow needle felt and stitchless seam', (0.60, 0.77, 0.08), rough=0.87)
        # One continuous sinusoidal seam separates two curved felt panels.
        # This is an original design parameter on a generic unbranded ball.
        latitude = np.pi * (v - 0.5)
        seam_latitude = 0.76 * np.sin(4 * np.pi * u + 0.4)
        slope = 1.52 * np.cos(4 * np.pi * u + 0.4)
        width_correction = np.sqrt(1 + (slope / np.maximum(np.cos(latitude), 0.40)) ** 2)
        distance = np.abs(latitude - seam_latitude) / width_correction
        seam = np.clip((0.033 - distance) / 0.014, 0, 1)
        seam = seam * seam * (3 - 2 * seam)
        felt = np.array([0.79, 0.86, 0.18]) + 0.065 * grain[..., None]
        rubber = np.array([0.88, 0.86, 0.71]) + 0.025 * grain[..., None]
        color = felt * (1 - seam[..., None]) + rubber * seam[..., None]
        roughness = (0.89 - 0.18 * seam + 0.035 * grain)[..., None]
        height = 0.057 * grain * (1 - seam) - 0.13 * seam
    else:
        material = blib.mat('Matte orange moulded plastic', (0.92, 0.24, 0.025), rough=0.66)
        color = np.array([0.95, 0.48, 0.16]) + 0.012 * grain[..., None]
        roughness = (0.68 + 0.028 * grain)[..., None]
        height = 0.018 * grain
    normal = np.stack([
        np.roll(height, 1, axis=1) - np.roll(height, -1, axis=1),
        np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0),
        np.ones_like(height),
    ], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1)[..., None]
    tree = material.node_tree
    shader = tree.nodes['Principled BSDF']
    for i, (label, data, color_space, slot) in enumerate((
        ('Base color', color, 'sRGB', 'Base Color'),
        ('Roughness', roughness, 'Non-Color', 'Roughness'),
        ('Normal', normal * 0.5 + 0.5, 'Non-Color', 'Normal'),
    )):
        node = image_node(tree, label, np.clip(data, 0, 1), color_space, (-600, 250 - i * 280))
        if slot == 'Normal':
            tangent = tree.nodes.new('ShaderNodeNormalMap')
            tree.links.new(node.outputs['Color'], tangent.inputs['Color'])
            tree.links.new(tangent.outputs['Normal'], shader.inputs[slot])
        else:
            tree.links.new(node.outputs['Color'], shader.inputs[slot])
    return material


def make_ball(asset_id, recipe, lod):
    radius = recipe['diameter_m'] / 2
    segments, rings = ((64, 32), (24, 12))[lod]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius)
    ball = bpy.context.object
    ball.name = f'{asset_id}__lod{lod}__shell'
    ball.data.name = ball.name
    ball.data.materials.append(make_material(recipe['finish'] == 'felt'))
    for face in ball.data.polygons:
        face.use_smooth = True
    ball['asset_id'] = asset_id
    ball['collider'] = 'sphere'
    ball['collider_radius_m'] = radius
    ball['nominal_mass_kg'] = recipe['mass_kg']
    ball['physics_verified'] = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = args.output.resolve()
    for asset_id in RECIPES:
        folder = out / asset_id / 'v1'
        if folder.exists():
            parser.error(f'version already exists at {folder}; use a new build directory')
    for asset_id, recipe in RECIPES.items():
        folder = out / asset_id / 'v1'
        folder.mkdir(parents=True, exist_ok=True)
        for lod in (0, 1):
            blib.setup()
            units = bpy.context.scene.unit_settings
            units.system = 'METRIC'
            units.length_unit = 'METERS'
            make_ball(asset_id, recipe, lod)
            if lod == 0:
                bpy.ops.wm.save_as_mainfile(filepath=str(folder / 'master.blend'), compress=True)
            blib.export(str(folder / f'lod{lod}.glb'), tangents=True)


if __name__ == '__main__':
    main()
