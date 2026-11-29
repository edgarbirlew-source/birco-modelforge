"""Bake seamless candidate material textures with ModelForge scenery noise."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from recon.scenery.scnlib import fbm


def periodic_noise(size, cells, seed, octaves=2):
    """Sample ModelForge periodic noise at the centres of the tile's texels."""
    uv = (np.arange(size, dtype=float) + 0.5) / size
    x, y = np.meshgrid(uv, uv)
    nx, ny = cells
    coords = np.stack((x.ravel() * nx, y.ravel() * ny, np.zeros(size * size)), axis=1)
    return fbm(coords, octaves, seed, period=(nx, ny, 1)).reshape(x.shape)


def concrete(size, seed):
    broad = periodic_noise(size, (6, 6), seed)
    grain = periodic_noise(size, (105, 105), seed + 11)
    clusters = periodic_noise(size, (26, 26), seed + 23)
    pits = np.clip((0.38 - grain) / 0.27, 0, 1) ** 2
    aggregate = np.clip((grain - 0.63) / 0.24, 0, 1) * clusters
    mottling = (broad - 0.5) * .20 + (grain - .5) * .11 + aggregate * .19 - pits * .17
    base = np.array([0.56, 0.54, 0.51]) + mottling[..., None]
    height = (broad - .5) * .004 + (clusters - .5) * .0012 + (grain - .5) * .0015 - pits * .003
    return base, height, 1 - .30 * pits, .82 + .13 * pits - .08 * aggregate, 0


def steel(size, seed):
    grain = periodic_noise(size, (7, 122), seed, octaves=1)
    scratches = periodic_noise(size, (3, 63), seed + 12, octaves=1)
    broad = periodic_noise(size, (5, 8), seed + 25)
    lines = np.clip((0.34 - scratches) / 0.28, 0, 1) ** 2
    mottling = (broad - .5) * .045 + (grain - .5) * .058 - lines * .02
    base = np.array([0.72, 0.73, 0.74]) + mottling[..., None]
    height = (grain - .5) * .00007 + (broad - .5) * .000013 - lines * .000035
    return base, height, np.ones_like(height), .31 + (grain - .5) * .21 + lines * .09, 1


MATERIALS = (
    ("mat-concrete-cast", concrete, 1.0, 0.012, 381),
    ("mat-steel-brushed", steel, 0.25, 0.00016, 762),
)


def normals_from_height(height, tile_m):
    half_texel_inverse = height.shape[0] / (2 * tile_m)
    du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * half_texel_inverse
    # Image row grows down and the OpenGL normal's V coordinate grows up.
    dv = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * half_texel_inverse
    normals = np.stack((-du, -dv, np.ones_like(height)), axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    return normals * .5 + .5


def image_record(path, pixels, space, bit_depth=8):
    scale = (1 << bit_depth) - 1
    dtype = np.uint8 if bit_depth == 8 else np.uint16
    data = np.rint(np.clip(pixels, 0, 1) * scale).astype(dtype)
    Image.fromarray(data).save(path, compress_level=9)
    raw = path.read_bytes()
    return {
        "file": path.name, "sha256": sha256(raw).hexdigest(), "bytes": len(raw),
        "color_space": space, "bit_depth": bit_depth,
    }


def average_four(surface):
    size = surface.shape[0] // 2
    return surface.reshape((size, 2, size, 2, *surface.shape[2:])).mean(axis=(1, 3))


def bake(directory):
    directory = directory.resolve()
    if directory.exists():
        raise FileExistsError(directory)
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".surface-build-", dir=directory.parent) as staging:
        output = Path(staging) / directory.name
        output.mkdir()
        assets = []
        for material_id, generate, tile_m, height_range_m, seed in MATERIALS:
            base, height, ao, roughness, metallic = generate(512, seed)
            tiers = {}
            for size in (512, 256):
                dest = output / material_id / str(size)
                dest.mkdir(parents=True)
                normal = normals_from_height(height, tile_m)
                orm = np.stack((ao, roughness, np.full_like(height, metallic)), axis=-1)
                height_normalized = height / height_range_m + 0.5
                if height_normalized.min() < 0 or height_normalized.max() > 1:
                    raise ValueError(f"{material_id} height exceeds encoding range")
                tiers[str(size)] = {
                    "base_color": image_record(dest / "base_color.png", base, "sRGB"),
                    "normal": image_record(dest / "normal.png", normal, "linear"),
                    "orm": image_record(dest / "orm.png", orm, "linear"),
                    "height": image_record(dest / "height.png", height_normalized, "linear", 16),
                }
                if size == 512:
                    base, height, ao, roughness = map(average_four, (base, height, ao, roughness))
            assets.append({
                "id": material_id, "tile_m": tile_m, "height_range_m": height_range_m,
                "seed": seed, "metallic": metallic, "tiers": tiers,
            })
        manifest = {
            "format": "modelforge-materials/1",
            "version": 1,
            "status": "unreviewed_candidate",
            "source": "ModelForge original procedural bake with recon/scenery/scnlib.py",
            "specimen_dimensions": "unknown",
            "tile_scale_provenance": "authored_design",
            "normal_convention": "OpenGL tangent space, +Y",
            "orm_channels": {"r": "ambient_occlusion", "g": "roughness", "b": "metallic"},
            "height_decode": "(sample_0_to_1 - 0.5) * height_range_m",
            "rights": "pending_owner_review; no third-party source assets",
            "assets": assets,
        }
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        output.rename(directory)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New directory for the immutable material version")
    bake(parser.parse_args().directory)
