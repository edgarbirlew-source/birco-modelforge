"""Bake the generated rock's vertex colors into a portable glTF material using Blender."""
from pathlib import Path
import sys

import bpy


def bake(source, target, atlas_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=True)
    mesh, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    material = mesh.data.materials[0]
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    output = next(node for node in nodes if node.type == "OUTPUT_MATERIAL")
    principled = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    colors = mesh.data.color_attributes.active_color
    if not colors:
        raise ValueError(f"{source} has no generated vertex colors")
    attribute = nodes.new("ShaderNodeVertexColor")
    attribute.layer_name = colors.name
    emission = nodes.new("ShaderNodeEmission")
    links.new(attribute.outputs["Color"], emission.inputs["Color"])
    links.new(emission.outputs["Emission"], output.inputs["Surface"])

    image = bpy.data.images.new(target.stem, width=1024, height=1024, alpha=False)
    image_node = nodes.new("ShaderNodeTexImage")
    image_node.image = image
    nodes.active = image_node
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    bpy.ops.object.bake(type="EMIT", margin=8)
    image.filepath_raw = str(atlas_path)
    image.file_format = "PNG"
    image.save()
    image.pack()

    nodes.remove(emission)
    nodes.remove(attribute)
    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    links.new(image_node.outputs["Color"], principled.inputs["Base Color"])
    bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", export_extras=True,
                              export_vertex_color="NONE")


if __name__ == "__main__":
    bake(*(Path(arg).resolve() for arg in sys.argv[sys.argv.index("--") + 1:]))
