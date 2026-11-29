"""Bake Batch 01 masonry texture revisions onto exact staged GLB geometry."""
import argparse
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

REFERENCES = {
    "world-cmu-8x8x16-two-core": [
        "https://www.cmha.org/resource/cmu-tec-001/",
        "https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/pccp/04150/chapt6.cfm",
        "https://ambientcg.com/view?id=Concrete037",
    ],
    "world-cmu-4x8x16-solid": [
        "https://www.cmha.org/resource/cmu-tec-001/",
        "https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/pccp/04150/chapt6.cfm",
        "https://ambientcg.com/view?id=Concrete037",
    ],
    "ls-rock-granite-boulder": [
        "https://pubs.usgs.gov/of/2003/of03-221/htmldocs/bedrock_photos/95mw0209.htm",
        "https://pubs.usgs.gov/of/2004/1007/granite.html",
        "https://polyhaven.com/a/rock_boulder_dry",
    ],
    "ls-rock-sandstone-boulder": [
        "https://home.nps.gov/zion/learn/nature/sand-source.htm",
        "https://www.nps.gov/zion/learn/nature/temple-cap.htm",
        "https://polyhaven.com/a/sandstone_cracks",
    ],
}
COMPONENT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
CHANNELS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_glb(file):
    raw = file.read_bytes()
    assert struct.unpack_from("<III", raw) == (0x46546C67, 2, len(raw))
    size, kind = struct.unpack_from("<II", raw, 12)
    assert kind == 0x4E4F534A
    root = json.loads(raw[20:20 + size])
    binary_size, binary_kind = struct.unpack_from("<II", raw, 20 + size)
    assert binary_kind == 0x004E4942 and 28 + size + binary_size == len(raw)
    return root, bytearray(raw[28 + size:])


def write_glb(file, gltf, binary):
    file.parent.mkdir(parents=True, exist_ok=True)
    gltf["buffers"][0]["byteLength"] = len(binary)
    header = json.dumps(gltf, separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    binary += b"\x00" * (-len(binary) % 4)
    file.write_bytes(
        struct.pack("<IIIII", 0x46546C67, 2, 28 + len(header) + len(binary), len(header), 0x4E4F534A)
        + header
        + struct.pack("<II", len(binary), 0x004E4942)
        + binary
    )


def accessor(gltf, binary, index):
    location = gltf["accessors"][index]
    view = gltf["bufferViews"][location["bufferView"]]
    dtype = np.dtype(COMPONENT[location["componentType"]])
    channels = CHANNELS[location["type"]]
    return np.ndarray(
        (location["count"], channels),
        dtype=dtype,
        buffer=binary,
        offset=view.get("byteOffset", 0) + location.get("byteOffset", 0),
        strides=(view.get("byteStride", dtype.itemsize * channels), dtype.itemsize),
    )


def replace_preexisting_images(gltf, binary):
    # Keep all non-image buffer views and offsets byte-for-byte, including UVs and tangents.
    views = gltf["bufferViews"]
    image_views = {image["bufferView"] for image in gltf.get("images", [])}
    keep = max(view.get("byteOffset", 0) + view["byteLength"]
               for i, view in enumerate(views) if i not in image_views)
    assert all(views[i].get("byteOffset", 0) >= keep for i in image_views)
    del binary[keep:]
    while views and len(views) - 1 in image_views:
        views.pop()
    assert not any(i < len(views) for i in image_views)
    gltf["images"], gltf["textures"] = [], []


def attach_png(gltf, binary, label, pixels):
    encoded = io.BytesIO()
    Image.fromarray(pixels, "RGB").save(encoded, format="PNG", compress_level=5)
    binary.extend(b"\x00" * (-len(binary) % 4))
    view = len(gltf["bufferViews"])
    image = len(gltf["images"])
    texture = len(gltf["textures"])
    gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": encoded.tell()})
    gltf["images"].append({"bufferView": view, "mimeType": "image/png", "name": label})
    gltf["textures"].append({"sampler": 0, "source": image})
    binary.extend(encoded.getvalue())
    return texture


def as_rgb(x):
    return np.round(np.clip(x, 0, 255)).astype("uint8")


def packed_roughness(roughness):
    return as_rgb(np.stack([np.full_like(roughness, 255), roughness * 255, np.zeros_like(roughness)], axis=-1))


def normal_map(height, u_spacing, v_spacing, periodic=False):
    if periodic:
        du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / 2
        dv = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / 2
    else:
        dv, du = np.gradient(height)
    dx = np.clip(-du / u_spacing, -1.2, 1.2)
    dy = np.clip(-dv / v_spacing, -1.2, 1.2)
    nz = 1 / np.sqrt(dx * dx + dy * dy + 1)
    return as_rgb(np.stack([dx * nz, dy * nz, nz], axis=-1) * 127.5 + 127.5)


def periodic_variation(rng, size, sigma):
    field = gaussian_filter(rng.standard_normal((size, size), dtype=np.float32), sigma, mode="wrap")
    return field / field.std()


def concrete_maps(coarse, size=640):
    # The existing unit UVs tile every eight inches. All physical dimensions here are in millimeters.
    tile_mm = 203.2
    spacing = tile_mm / size
    rng = np.random.default_rng(941 if coarse else 642)
    paste = periodic_variation(rng, size, 18)
    fine = periodic_variation(rng, size, 1.2)
    sand = periodic_variation(rng, size, 2.1)
    diffuse = 147 + paste * 3.4 + sand * 1.5 + fine * 1.6 - np.maximum(sand - 0.8, 0) * 4
    color = diffuse[..., None] * np.array([1.022, 1.003, 0.971], dtype=np.float32)
    height = 0.000035 * paste + 0.000026 * fine + 0.00007 * sand
    roughness = 0.80 + 0.016 * paste + 0.025 * sand
    for _ in range(1000 if coarse else 1280):
        radius = np.clip(rng.lognormal(0.12 if coarse else -0.19, 0.64), 0.31, 3.45 if coarse else 2.45)
        cy, cx = rng.uniform(0, tile_mm, size=2)
        yi = np.arange(int((cy - 2 * radius) / spacing) - 1, int((cy + 2 * radius) / spacing) + 2)
        xi = np.arange(int((cx - 2 * radius) / spacing) - 1, int((cx + 2 * radius) / spacing) + 2)
        y = yi[:, None] * spacing - cy
        x = xi[None, :] * spacing - cx
        azimuth = rng.uniform(0, 2 * np.pi)
        shape = np.clip(np.hypot(x, y) / radius, 0, 4)
        angle = np.arctan2(y, x) + azimuth
        shape /= 1 + 0.18 * np.cos(2 * angle) + 0.11 * np.sin(5 * angle)
        indices = np.ix_(yi % size, xi % size)
        mask = np.clip((1.06 - shape) * 3.8, 0, 1)
        if rng.random() < (0.24 if coarse else 0.17):
            # Recessed irregular void, with a rounded opening and a less reflective interior.
            center = np.clip(1 - shape * shape, 0, 1)
            height[indices] -= center ** 0.8 * radius * 0.00037
            color[indices] -= center[..., None] * np.array([8, 8, 7])
            roughness[indices] += mask * 0.14
        else:
            # Distinct limestone, quartz and darker aggregate fragments, partly embedded in paste.
            base = rng.choice([124, 142, 163, 180], p=[0.18, 0.44, 0.28, 0.10])
            tint = rng.uniform(-5, 8)
            fragment = np.array([base + tint, base, base - 0.7 * tint], dtype=np.float32)
            mask = mask * rng.uniform(0.39, 0.85)
            color[indices] += (fragment - color[indices]) * mask[..., None]
            height[indices] += rng.uniform(-0.09, 0.14) * radius * 0.001 * mask
            roughness[indices] -= mask * rng.uniform(0.015, 0.16)
    # Atmospheric shading and precomputed cavity shadow are excluded from base color.
    return as_rgb(color), normal_map(height, spacing / 1000, spacing / 1000, True), packed_roughness(roughness)


def value_noise(points, wavelength, seed):
    coordinate = points / wavelength
    cell = np.floor(coordinate).astype(np.int32)
    fraction = coordinate - cell
    blend = fraction * fraction * (3 - 2 * fraction)
    result = np.zeros(len(points), dtype=np.float32)
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1):
                key = (
                    (cell[:, 0].astype(np.uint32) + x) * np.uint32(0x8DA6B343) ^
                    (cell[:, 1].astype(np.uint32) + y) * np.uint32(0xD8163841) ^
                    (cell[:, 2].astype(np.uint32) + z) * np.uint32(0xCB1AB31F) ^
                    np.uint32(seed * 1009)
                )
                key ^= key >> 16
                key *= np.uint32(0x7FEB352D)
                key ^= key >> 15
                key *= np.uint32(0x846CA68B)
                key ^= key >> 16
                weight = (blend[:, 0] if x else 1 - blend[:, 0])
                weight = weight * (blend[:, 1] if y else 1 - blend[:, 1])
                weight = weight * (blend[:, 2] if z else 1 - blend[:, 2])
                result += (key.astype(np.float64) / 2147483648 - 1) * weight
    return result


def mix_color(low, high, amount):
    low, high = np.array(low, dtype=np.float32), np.array(high, dtype=np.float32)
    return low + amount[..., None] * (high - low)


def granite_crystals(points):
    warped = points / 0.012
    warped += np.stack([value_noise(points, 0.0054, seed) for seed in (61, 42, 17)], axis=-1) * 0.15
    cells = np.floor(warped).astype(np.int32)
    best = np.full(len(points), np.inf, dtype=np.float32)
    next_best = best.copy()
    mineral = np.zeros(len(points), dtype=np.float32)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                centers = cells + [x, y, z]
                key = (
                    centers[:, 0].astype(np.uint32) * np.uint32(0x8DA6B343) ^
                    centers[:, 1].astype(np.uint32) * np.uint32(0xD8163841) ^
                    centers[:, 2].astype(np.uint32) * np.uint32(0xCB1AB31F)
                )
                key ^= key >> 16
                key *= np.uint32(0x7FEB352D)
                key ^= key >> 15
                key *= np.uint32(0x846CA68B)
                key ^= key >> 16
                dx = warped[:, 0] - centers[:, 0] - 0.14 - 0.72 * (key & 255) / 255
                dy = warped[:, 1] - centers[:, 1] - 0.14 - 0.72 * ((key >> 8) & 255) / 255
                dz = warped[:, 2] - centers[:, 2] - 0.14 - 0.72 * ((key >> 16) & 255) / 255
                distance = dx * dx + dy * dy * 1.16 + dz * dz * 0.92
                closer = distance < best
                next_best = np.where(closer, best, np.minimum(next_best, distance))
                best = np.where(closer, distance, best)
                mineral = np.where(closer, (key >> 24) / 255, mineral)
    edges = np.clip((next_best - best) * 3.8, 0, 1)
    return mineral, edges


def granite(points, detail=True):
    weather = value_noise(points, 0.19, 48)
    rind = value_noise(points, 0.38, 11)
    x, y, z = points.T
    palette_blend = np.clip(0.46 + 0.24 * rind + 0.26 * weather, 0, 1)
    color = mix_color([117, 112, 108], [152, 144, 137], palette_blend)
    roughness = np.full(len(points), 0.78, dtype=np.float32) + .045 * weather
    height = 0.0008 * weather + 0.0016 * value_noise(points, 0.075, 77)
    # Main joint crosses the near face. Splays taper where they meet that break.
    main_joint = 0.24 * x + y + 0.33 * z - 0.76
    fracture_bend = 0.034 * weather + 0.013 * value_noise(points, 0.076, 95)
    for plane, width, continuity, depth in (
        (main_joint, 0.0052, 0.69 + weather, 0.0044),
        (-0.52 * x + 0.70 * y + 0.54 * z - 0.61, 0.0044, 0.43 - rind + weather, 0.0027),
        (-0.42 * x + y + 0.15 * z - 0.75, 0.0037, 0.32 - weather + 0.6 * rind, 0.0016),
    ):
        trace = plane + fracture_bend
        active = np.clip(continuity * 2, 0, 1)
        stained = np.exp(-((trace - 0.003) / (1.85 * width)) ** 2) * active
        groove = np.exp(-(trace / width) ** 2) * active
        color -= stained[..., None] * np.array([28, 30, 31], np.float32)
        height -= groove * depth
        roughness += 0.087 * groove
    if detail:
        # Angular interlocking crystals average around a centimeter, with fine dark mica in between.
        mineral, edge = granite_crystals(points)
        quartz = np.clip((mineral - 0.56) * 3.6, 0, 0.82)
        feldspar = np.clip((0.55 - mineral) * 3.8, 0, 0.76)
        shadow_mica = mineral < 0.087
        detail_mica = np.clip((value_noise(points, 0.0055, 17) - 0.36) * 3, 0, 0.6)
        color += edge[..., None] * quartz[..., None] * np.array([24, 31, 38], np.float32)
        color += edge[..., None] * feldspar[..., None] * np.array([30, 17, 11], np.float32)
        mica = np.maximum(shadow_mica * (0.20 + edge * 0.75), detail_mica)
        color -= mica[..., None] * np.array([61, 58, 54], np.float32)
        height += 0.00072 * quartz * edge + 0.00044 * feldspar * edge - 0.00085 * mica
        roughness -= 0.21 * quartz * edge + 0.11 * mica
        grit = value_noise(points, 0.0023, 69)
        color += 2.5 * grit[..., None]
        height += 0.00035 * grit
    else:
        color += [9, 8, 8]
    return color, height, roughness


def sandstone(points, detail=True):
    x, y, z = points.T
    weather = value_noise(points, 0.19, 6)
    warp = value_noise(points, 0.53, 28)
    # Shared world-space deposition axis across UV charts. Laminae pinch and bend across the body.
    depth = y + 0.10 * x - 0.065 * z + 0.051 * warp + 0.012 * weather
    phase = depth * 46 + 0.38 * np.sin(depth * 20 + x * 1.45) + 0.29 * np.sin(depth * 46 - z * 2.6)
    cement = np.clip(0.5 + 0.23 * np.sin(phase) + 0.14 * np.sin(depth * 17 - 0.8) + 0.13 * weather, 0, 1)
    color = mix_color([134, 95, 66], [186, 151, 114], cement)
    stain = np.clip(0.15 + 0.40 * warp + 0.21 * weather, 0, 1)
    color += stain[..., None] * np.array([10, -3, -7], np.float32)
    roughness = 0.805 + 0.075 * cement + 0.027 * weather
    height = 0.0023 * cement + 0.0018 * weather
    if detail:
        fine_phase = depth * 243 + 0.58 * value_noise(points, 0.105, 64)
        fine_bed = np.sin(fine_phase) * 0.5 + np.sin(fine_phase * 1.53 + 1.23) * 0.31
        parting_profile = (0.5 + 0.5 * np.sin(phase + 0.5)) ** 15
        parting = parting_profile * np.clip(0.49 + weather, 0.08, 0.9)
        sand = value_noise(points, 0.0038, 31)
        dust = value_noise(points, 0.012, 3)
        color += fine_bed[..., None] * np.array([7, 6, 5], np.float32)
        color -= parting[..., None] * np.array([16, 17, 14], np.float32)
        color += (8 * sand + 6 * dust)[..., None]
        roughness -= parting * 0.05
        roughness += 0.035 * sand
        height += 0.00078 * fine_bed - 0.0034 * parting + 0.00058 * sand + 0.0006 * dust
    return color, height, roughness


def raster_surface(uv, positions, faces, size):
    world = np.full((size, size, 3), np.nan, dtype=np.float32)
    metric = np.ones((size, size, 2), dtype=np.float32)
    for face in faces:
        triangle = uv[face] * size - 0.5
        low = np.maximum(0, np.ceil(triangle.min(axis=0)).astype(int))
        high = np.minimum(size - 1, np.floor(triangle.max(axis=0)).astype(int))
        if np.any(low > high):
            continue
        axes = (triangle[1:] - triangle[0]).T
        determinant = axes[0, 0] * axes[1, 1] - axes[0, 1] * axes[1, 0]
        if abs(determinant) < 1e-10:
            continue
        inverse = np.array([[axes[1, 1], -axes[0, 1]], [-axes[1, 0], axes[0, 0]]]) / determinant
        ix, iy = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
        relative = np.stack([ix - triangle[0, 0], iy - triangle[0, 1]], axis=-1)
        weights = relative @ inverse.T
        mask = (weights[..., 0] >= -1e-6) & (weights[..., 1] >= -1e-6) & (weights.sum(axis=-1) <= 1 + 1e-6)
        origin = positions[face[0]]
        edges = positions[face[1:]] - origin
        world[iy[mask], ix[mask]] = origin + weights[mask] @ edges
        metric[iy[mask], ix[mask]] = np.linalg.norm(inverse.T @ edges, axis=1)
    return world, metric


def rock_maps(gltf, binary, prim, shader, size=1280):
    uv = accessor(gltf, binary, prim["attributes"]["TEXCOORD_0"])
    positions = accessor(gltf, binary, prim["attributes"]["POSITION"])
    faces = accessor(gltf, binary, prim["indices"]).reshape(-1, 3)
    world, metric = raster_surface(uv, positions, faces, size)
    covered = np.isfinite(world[:, :, 0])
    color, height, roughness = shader(world[covered])
    # Dilate UV charts with their nearest valid texels. No black edges at filtered mip levels.
    nearest = distance_transform_edt(~covered, return_distances=False, return_indices=True)
    grid = np.zeros((size, size, 5), dtype=np.float32)
    grid[covered] = np.column_stack([color, height, roughness])
    grid = grid[tuple(nearest)]
    metric = metric[tuple(nearest)]
    normal = normal_map(grid[:, :, 3], np.maximum(metric[:, :, 0], 0.0005), np.maximum(metric[:, :, 1], 0.0005))
    return as_rgb(grid[:, :, :3]), normal, packed_roughness(grid[:, :, 4])


def linear_color(srgb):
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def revise(source, destination, asset_id, concrete, shader):
    gltf, binary = read_glb(source)
    source_geometry = {}
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            for role, index in dict(prim["attributes"], indices=prim["indices"]).items():
                if role != "COLOR_0":
                    source_geometry[index] = accessor(gltf, binary, index).tobytes()
    prim = gltf["meshes"][0]["primitives"][0]
    material = gltf["materials"][prim["material"]]
    pbr = material["pbrMetallicRoughness"]
    if "TEXCOORD_0" in prim["attributes"]:
        if concrete is not None:
            color, normal, roughness = concrete
        else:
            color, normal, roughness = rock_maps(gltf, binary, prim, shader)
        replace_preexisting_images(gltf, binary)
        label = material["name"] + " v2"
        pbr["baseColorTexture"] = {"index": attach_png(gltf, binary, label + " color", color)}
        normal_index = attach_png(gltf, binary, label + " normal", normal)
        pbr["metallicRoughnessTexture"] = {"index": attach_png(gltf, binary, label + " roughness", roughness)}
        pbr["roughnessFactor"] = 1
        material["normalTexture"] = {"index": normal_index, "scale": 0.86 if concrete is not None else 0.82}
    else:
        positions = accessor(gltf, binary, prim["attributes"]["POSITION"])
        colors = accessor(gltf, binary, prim["attributes"]["COLOR_0"])
        color, _, roughness = shader(positions, detail=False)
        color = linear_color(color / 255)
        if np.issubdtype(colors.dtype, np.integer):
            color = np.round(color * np.iinfo(colors.dtype).max)
        colors[:, :3] = color
        pbr["roughnessFactor"] = float(roughness.mean())
    gltf["asset"].setdefault("extras", {})["modelForgeRevision"] = {
        "assetId": asset_id,
        "version": 2,
        "sourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "references": REFERENCES[asset_id],
    }
    write_glb(destination, gltf, binary)
    result, result_data = read_glb(destination)
    for index, data in source_geometry.items():
        assert result["accessors"][index] == gltf["accessors"][index]
        assert accessor(result, result_data, index).tobytes() == data, (asset_id, source.name, index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--asset", choices=list(REFERENCES))
    args = parser.parse_args()
    manifest = {entry["id"]: entry for entry in json.loads((args.source / "manifest.json").read_text())}
    for asset_id in (args.asset,) if args.asset else REFERENCES:
        concrete = concrete_maps("two-core" in asset_id) if "cmu" in asset_id else None
        shader = granite if "granite" in asset_id else sandstone
        for file in manifest[asset_id]["files"]:
            source = args.source / file["archive_file"]
            assert hashlib.sha256(source.read_bytes()).hexdigest() == file["sha256"]
            target = args.destination / file["archive_file"]
            revise(source, target, asset_id, concrete, shader)
            print(f"{asset_id}/{target.name} {target.stat().st_size:,} bytes {hashlib.sha256(target.read_bytes()).hexdigest()}", flush=True)


if __name__ == "__main__":
    main()
