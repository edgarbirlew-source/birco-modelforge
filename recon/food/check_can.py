"""Reimport the candidate can LODs into Blender and verify their geometry."""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy


def check(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    parts = {o.name.rsplit("__", 1)[-1]: o for o in bpy.context.scene.objects if o.type == "MESH"}
    assert set(parts) == {"can_shell", "pull_tab", "rivet", "sealed_score"}, path
    can = parts["can_shell"]
    vertices = [can.matrix_world @ v.co for v in can.data.vertices]
    spans = [max(v[i] for v in vertices) - min(v[i] for v in vertices) for i in range(3)]
    assert all(abs(a - b) < 1e-6 for a, b in zip(spans, [.0661, .0661, .12222])), spans
    contact = [v for v in vertices if abs(v.z) < 1e-7]
    assert contact and all(abs(math.hypot(v.x, v.y) - .024) < 1e-7 for v in contact), path
    triangles = 0
    for label, obj in parts.items():
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=1e-6)
        assert all(e.is_manifold for e in mesh.edges), label
        assert mesh.calc_volume(signed=True) > 0, label
        assert all(f.calc_area() > 1e-12 for f in mesh.faces), label
        triangles += len(mesh.faces)
        mesh.free()
        assert obj.data.uv_layers and any(
            n.type == "TEX_IMAGE" and n.image.packed_file
            for material in obj.data.materials for n in material.node_tree.nodes
        ), label
    return {"file": path.name, "triangles": triangles, "dimensions_m": spans,
            "base_contact_diameter_m": .048, "outward_watertight_parts": list(parts),
            "embedded_pbr_base_color": True}


if __name__ == "__main__":
    directory, report = map(Path, sys.argv[sys.argv.index("--") + 1:])
    results = [check(directory.resolve() / f"lod{level}.glb") for level in range(2)]
    assert results[1]["triangles"] < results[0]["triangles"]
    report.write_text(json.dumps(results, indent=2) + "\n")
    print("PASS: 2 GLB round trips, 4 editable parts, verified scale, contact and winding")
