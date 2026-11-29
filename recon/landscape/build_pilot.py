"""Export the representative ModelForge rock and terrain candidates without changing the live library."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

import lsc_rocks_g1 as rocks
import lsc_terrain_g1 as terrain
from glbx import Scene
from tex import png, seam_score

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "landscape" / "pilot"
ROCK_IDS = {
    "granite_boulder_a": "ls-rock-granite-boulder",
    "sandstone_block": "ls-rock-sandstone-boulder",
}
TERRAIN_ID = "ls-terr-georgia-red-clay-soil"


def entry(asset_id, scene, extra):
    path = OUT / f"{asset_id}-v1.glb"
    size, triangles = scene.write(path, extra)
    return describe(asset_id, path, size, triangles)


def describe(asset_id, path, size, triangles):
    return {
        "id": asset_id,
        "kind": "prop",
        "glb": path.name,
        "bytes": size,
        "triangles": triangles,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def export_rocks():
    for item in rocks.ROCKS:
        if item[0] not in ROCK_IDS:
            continue
        asset_id = ROCK_IDS[item[0]]
        meshes, info = rocks.make(item)
        metadata = {key: value for key, value in info.items() if key not in ("build_s", "size_note")}
        metadata["dimension_provenance"] = "measured mesh; generic design scale"
        scene = Scene(asset_id)
        scene.mat("rock_matte", rough=.9)
        master = meshes[0]
        node = scene.node(master.name, master)
        scene.node(item[0], None, [node], extras=metadata, root=True)
        path = OUT / f"{asset_id}-v1.glb"
        atlas = OUT / f"{asset_id}-base.png"
        with TemporaryDirectory() as tmp:
            raw = Path(tmp) / path.name
            _, triangles = scene.write(raw, metadata)
            bake_script = Path(__file__).with_name("bake_rock.py")
            baked = subprocess.run([
                "blender", "-b", "-t", "2", "--python-exit-code", "1", "--python", str(bake_script),
                "--", str(raw), str(path), str(atlas),
            ], capture_output=True, text=True)
            if baked.returncode:
                raise RuntimeError(baked.stdout + baked.stderr)
        result = describe(asset_id, path, path.stat().st_size, triangles)
        result["base_color_atlas"] = {"path": atlas.name, "sha256": hashlib.sha256(atlas.read_bytes()).hexdigest()}
        result["lod_triangles"] = info["lod_tris"]
        result["mesh_m"] = info["size_m"]
        # A standalone file per LOD prevents simultaneous rendering of overlapping meshes.
        result["lower_lods"] = []
        for lod, mesh in enumerate(meshes[1:], 1):
            lod_scene = Scene(asset_id)
            lod_scene.mat("rock_matte", rough=.9)
            lod_scene.node(mesh.name, mesh, root=True)
            result["lower_lods"].append(entry(f"{asset_id}-lod{lod}", lod_scene, {"lod": lod}))
        yield result


def export_terrain():
    mat_id, _, generator, seed, _ = next(
        material for material in terrain.MATERIALS if material[0] == "georgia_red_clay"
    )
    material = generator(seed)
    base, normal, orm, _ = terrain.finish(material, aa=False)
    maps = {
        "base": png(base),
        "normal": png(normal),
        "orm": png(orm),
    }
    for name, data in maps.items():
        (OUT / f"{TERRAIN_ID}-{name}.png").write_bytes(data)
    height = np.repeat(material.h[..., None], 3, axis=-1)
    (OUT / f"{TERRAIN_ID}-height.png").write_bytes(png(height))
    scene = Scene(TERRAIN_ID)
    scene.mat(mat_id, rough=1.0, metal=1.0, tex=maps)
    mesh = terrain.tile_mesh(f"{mat_id}__lod0__tile", mat_id, material, material.tile_m, (0, 0, 0))
    scene.node(mesh.name, mesh, root=True)
    metadata = {
        "tile_m": material.tile_m,
        "relief_m": material.relief_m,
        "dimension_provenance": "design tile repeat; physical site dimensions unknown",
        "munsell_reference": material.meta["munsell"],
    }
    result = entry(TERRAIN_ID, scene, metadata)
    result["seam_ratios"] = {
        "base": seam_score(base),
        "height": seam_score(material.h),
        "normal": seam_score(normal),
        "orm": seam_score(orm),
    }
    return result


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    models = [*export_rocks(), export_terrain()]
    (OUT / "manifest.json").write_text(json.dumps({"models": models}, indent=2) + "\n")
    print(json.dumps(models, indent=2))
