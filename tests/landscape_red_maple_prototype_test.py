"""Check the generated red maple prototype's separate exports and LOD bounds."""
import io
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image
import trimesh


def read_glb(path):
    with path.open("rb") as source:
        magic, version, _ = struct.unpack("<4sII", source.read(12))
        assert magic == b"glTF" and version == 2, path
        length, kind = struct.unpack("<I4s", source.read(8))
        assert kind == b"JSON", path
        document = json.loads(source.read(length))
        length, kind = struct.unpack("<I4s", source.read(8))
        assert kind == b"BIN\x00", path
        return document, source.read(length)


def floats(document, binary, index, components):
    accessor = document["accessors"][index]
    view = document["bufferViews"][accessor["bufferView"]]
    assert accessor["componentType"] == 5126 and "byteStride" not in view
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    return np.frombuffer(binary, "<f4", accessor["count"] * components, offset).reshape(-1, components)


def check_wood(path):
    scene = trimesh.load(path, force="scene", process=False)
    bark, = [geometry for name, geometry in scene.geometry.items() if name.endswith("__bark")]
    mesh = trimesh.Trimesh(vertices=bark.vertices, faces=bark.faces, process=False)
    mesh.merge_vertices(digits_vertex=6)
    assert mesh.is_watertight, f"{path}: a woody tube has an open or pinched end"
    assert mesh.is_winding_consistent, f"{path}: a woody cap has reversed winding"
    shells = mesh.split(only_watertight=False)
    assert all(shell.volume > 0 for shell in shells), f"{path}: an inverted woody shell"
    return len(shells)


def check(directory):
    reference_extents = None
    previous_count = float("inf")
    for lod in range(3):
        suffix = f"_lod{lod}" if lod else ""
        path = directory / f"tree_red_maple{suffix}_v1.glb"
        doc, binary = read_glb(path)
        scene, = doc["scenes"]
        root, = scene["nodes"]
        children = [doc["nodes"][child] for child in doc["nodes"][root]["children"]]
        assert len(children) == 2, path
        assert all(f"__lod{lod}__" in child["name"] for child in children), path

        mins, maxes, triangles = [], [], 0
        for child in children:
            primitive, = doc["meshes"][child["mesh"]]["primitives"]
            attrs = primitive["attributes"]
            position = doc["accessors"][attrs["POSITION"]]
            mins.append(position["min"])
            maxes.append(position["max"])
            count = doc["accessors"][primitive["indices"]]["count"]
            assert count % 3 == 0, path
            triangles += count // 3
            assert {"NORMAL", "TANGENT", "TEXCOORD_0", "_WIND_A", "_WIND_B", "_WIND_C"} <= attrs.keys(), path
            tangent = floats(doc, binary, attrs["TANGENT"], 4)
            normal = floats(doc, binary, attrs["NORMAL"], 3)
            np.testing.assert_allclose(np.linalg.norm(tangent[:, :3], axis=1), 1, atol=2e-6, err_msg=str(path))
            np.testing.assert_allclose(np.sum(tangent[:, :3] * normal, axis=1), 0, atol=2e-6, err_msg=str(path))
            assert np.isin(tangent[:, 3], (-1, 1)).all(), path
            if child["name"].endswith("__bark"):
                points = floats(doc, binary, attrs["POSITION"], 3)
                _, first, copies = np.unique(np.round(points, 6), axis=0, return_index=True, return_inverse=True)
                for channel in ("_WIND_A", "_WIND_B", "_WIND_C"):
                    wind = floats(doc, binary, attrs[channel], 4)
                    np.testing.assert_allclose(wind, wind[first[copies]], rtol=0, atol=1e-6,
                                               err_msg=f"{path}: {channel} differs at a woody seam")
        assert triangles < previous_count, path
        previous_count = triangles
        extents = np.max(maxes, axis=0) - np.min(mins, axis=0)
        if lod == 0:
            assert triangles <= 70_000 and path.stat().st_size <= 10_000_000, path
            height = extents[1]
            spread = max(extents[0], extents[2])
            assert 60 * .3048 <= height <= 75 * .3048, height
            assert 25 * .3048 <= spread <= 35 * .3048, spread
            reference_extents = extents
        else:
            np.testing.assert_allclose(extents, reference_extents, rtol=.08, err_msg=str(path))
        shells = check_wood(path)
        print(f"{path.name}: {triangles:,} triangles, {shells} closed woody shells, valid tangent basis")
    print("red maple prototype geometry budgets and bounds OK")


def check_billboard(directory):
    path = directory / "tree_red_maple_lod3_v1.glb"
    doc, binary = read_glb(path)
    mesh, = doc["meshes"]
    primitive, = mesh["primitives"]
    assert doc["accessors"][primitive["indices"]]["count"] == 12
    assert doc["accessors"][primitive["attributes"]["POSITION"]]["count"] == 8
    material, = doc["materials"]
    assert material["alphaMode"] == "MASK" and material["doubleSided"]
    image, = doc["images"]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    with Image.open(io.BytesIO(binary[start:start + view["byteLength"]])) as atlas:
        assert atlas.mode == "RGBA" and atlas.size == (1024, 1024)
        alpha = np.asarray(atlas)[..., 3]
    for tile in np.split(alpha, 2, axis=1):
        assert .1 < np.mean(tile > 127) < .7, "missing or opaque billboard silhouette"
        assert not any(edge.any() for edge in (tile[0], tile[-1], tile[:, 0], tile[:, -1])), "billboard alpha touches an atlas edge"
    print("billboard retains both silhouettes, one alpha atlas and four triangles")


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    check(directory)
    check_billboard(directory)
