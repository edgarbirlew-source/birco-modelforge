"""Build and render editable ModelForge material swatches in Blender."""
from argparse import ArgumentParser
import json
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def load_material(root, asset):
    material = bpy.data.materials.new(asset["id"])
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    bsdf = nodes.get("Principled BSDF")
    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-690, 80)

    textures = {}
    for row, (kind, record) in enumerate(asset["tiers"]["512"].items()):
        texture = nodes.new("ShaderNodeTexImage")
        texture.label = kind.replace("_", " ").title()
        texture.image = bpy.data.images.load(
            str(root / asset["id"] / "512" / record["file"]), check_existing=True
        )
        texture.image.colorspace_settings.name = "sRGB" if kind == "base_color" else "Non-Color"
        texture.extension = "REPEAT"
        texture.location = (-460, 280 - row * 290)
        textures[kind] = texture
        link(uv.outputs["UV"], texture.inputs["Vector"])

    link(textures["base_color"].outputs["Color"], bsdf.inputs["Base Color"])
    normal = nodes.new("ShaderNodeNormalMap")
    normal.location = (-135, -40)
    link(textures["normal"].outputs["Color"], normal.inputs["Color"])
    link(normal.outputs["Normal"], bsdf.inputs["Normal"])
    orm = nodes.new("ShaderNodeSeparateColor")
    orm.location = (-135, -250)
    link(textures["orm"].outputs["Color"], orm.inputs["Color"])
    link(orm.outputs["Green"], bsdf.inputs["Roughness"])
    link(orm.outputs["Blue"], bsdf.inputs["Metallic"])
    return material


def apply_material(obj, material, u_metres, v_metres, tile_m, smooth=False):
    obj.data.materials.append(material)
    for loop in obj.data.uv_layers.active.data:
        loop.uv.x *= u_metres / tile_m
        loop.uv.y *= v_metres / tile_m
    for polygon in obj.data.polygons:
        polygon.use_smooth = smooth


def light(name, location, target, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=location)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    obj.data.energy = energy
    obj.data.shape = "DISK"
    obj.data.size = size
    obj.data.color = color
    return obj


def build(version, output):
    manifest = json.loads((version / "manifest.json").read_text())
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.world = bpy.data.worlds.new("Neutral ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .25

    panel_size, target_radius = 2.35, .57
    for x, asset in zip((-1.38, 1.38), manifest["assets"]):
        material = load_material(version, asset)
        bpy.ops.mesh.primitive_plane_add(size=panel_size, location=(x, -.30, 0))
        panel = bpy.context.object
        panel.name = asset["id"] + "-flat"
        apply_material(panel, material, panel_size, panel_size, asset["tile_m"])

        repeats = round(2 * pi * target_radius / asset["tile_m"])
        circumference = repeats * asset["tile_m"]
        radius = circumference / (2 * pi)
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=64, ring_count=32, radius=radius, location=(x, 1.30, radius + .04),
        )
        sphere = bpy.context.object
        sphere.name = asset["id"] + "-curved"
        apply_material(sphere, material, circumference, circumference / 2, asset["tile_m"], smooth=True)

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.022))
    floor = bpy.data.materials.new("Neutral swatch background")
    floor.diffuse_color = (.066, .071, .080, 1)
    bpy.context.object.data.materials.append(floor)

    bpy.ops.object.camera_add(location=(0, -6, 6.6))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, .28, .1)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 6.5
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = 900
    scene.render.resolution_y = 620
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    key = light("Softbox", (-2.3, -1.4, 5.5), (0, .4, 0), 1250, 4.0, (1, 1, 1))
    fill = light("Fill", (3, 3, 4.8), (0, .3, 0), 700, 3.0, (.75, .82, 1))
    rake = light("Grazing light", (3.5, 1, 1.0), (0, .35, 0), 1250, 1.6, (1, .84, .69))
    rake.hide_render = True
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "material_swatches.blend"))

    scene.render.filepath = str(output / "studio.png")
    bpy.ops.render.render(write_still=True)
    key.hide_render = True
    fill.data.energy = 90
    rake.hide_render = False
    scene.render.filepath = str(output / "grazing.png")
    bpy.ops.render.render(write_still=True)


args = ArgumentParser(description=__doc__)
args.add_argument("version", type=Path)
args.add_argument("output", type=Path)
options = args.parse_args(sys.argv[sys.argv.index("--") + 1:])
build(options.version.resolve(), options.output.resolve())
