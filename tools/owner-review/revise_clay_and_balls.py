"""Build material-only Batch 01 v2 exports from the corresponding staged GLBs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates


CLAY = 'ls-terr-georgia-red-clay-soil'
TENNIS = 'sports-ball-tennis-type-2'
TABLE_TENNIS = 'sports-ball-table-tennis-40mm'
REFERENCES = {
    CLAY: [
        'https://soilseries.sc.egov.usda.gov/OSD_Docs/D/Davidson.html',
        'https://soilseries.sc.egov.usda.gov/OSD_Docs/C/CATAULA.html',
        'https://viticulture.uga.edu/ga-regions/piedmont/',
        'https://research.fs.usda.gov/download/treesearch/927.pdf',
    ],
    TENNIS: [
        'https://www.itftennis.com/media/2167/balls-ball-manufacture.pdf',
        'https://dunlopsports.com/en-gb/tennis/balls/fort-all-court-ts-4pet',
    ],
    TABLE_TENNIS: [
        'https://www.ittf.com/equipment-dft/ball-draft/',
        'https://joola.com/products/advanced-training-abs-table-tennis-balls',
        'https://db.ittf.com/sites/default/files/public/2026-02/2026_Statutes_v1_consolidated_clean.pdf',
    ],
}
MATERIAL_NOTES = {
    CLAY: 'Iron-rich Piedmont matrix with compacted clay peds and sparse muted quartz inclusions, at tile scale.',
    TENNIS: 'Fine felt fibers across two panels, with softened raised felt shoulders and a recessed bonded rubber seam.',
    TABLE_TENNIS: 'Smooth matte orange molded plastic, with a broad highlight, a close-up-only mold join and fine, low-amplitude relief.',
}
NAMES = {
    CLAY: 'Piedmont iron-rich clay, clay peds and quartz',
    TENNIS: 'Optic-yellow fine felt with bonded seam',
    TABLE_TENNIS: 'Matte molded orange plastic',
}


def smoothstep(start, end, value):
    x = np.clip((value - start) / (end - start), 0, 1)
    return x * x * (3 - 2 * x)


def grid(width, height):
    return np.meshgrid(
        (np.arange(width, dtype=np.float32) + 0.5) / width,
        (np.arange(height, dtype=np.float32) + 0.5) / height,
    )


def tile_field(rng, u, v, cells):
    values = rng.uniform(-1, 1, (cells, cells)).astype(np.float32)
    return map_coordinates(values, [v * cells, u * cells], order=3, mode='grid-wrap')


def soil_peds(rng, size, count, min_diameter_mm, max_diameter_mm):
    """Scatter irregular clay peds and store their rounded profiles and inherent tone."""
    height = np.zeros((size, size), dtype=np.float32)
    tone = np.zeros_like(height)
    for _ in range(count):
        x, y = rng.uniform(0, size, 2)
        radius = rng.uniform(min_diameter_mm, max_diameter_mm) * size / 4000
        tilt, phase = rng.uniform(0, 2 * np.pi, 2)
        stretch = rng.uniform(0.58, 1.10)
        half = int(np.ceil(radius * 1.5)) + 1
        px = np.arange(int(x) - half, int(x) + half + 1)
        py = np.arange(int(y) - half, int(y) + half + 1)
        dx, dy = np.meshgrid((px + 0.5 - x) / radius, (py + 0.5 - y) / radius)
        across = np.cos(tilt) * dx - np.sin(tilt) * dy
        along = (np.sin(tilt) * dx + np.cos(tilt) * dy) / stretch
        angle = np.arctan2(along, across)
        radial = np.hypot(across, along) / (1 + 0.15 * np.cos(3 * angle + phase) + 0.11 * np.sin(5 * angle))
        body = 1 - smoothstep(0.54, 1.14, radial)
        profile = body * (0.95 - 0.15 * np.minimum(radial, 1))
        depth = rng.uniform(0.00010, 0.00040) + radius / size * 0.050
        indices = np.ix_(py % size, px % size)
        height[indices] = np.maximum(height[indices], profile * depth)
        tone[indices] += body * rng.uniform(-0.74, 0.80)
    return height, np.clip(tone, -1.0, 1.0)


def clay_maps():
    size = 1536
    u, v = grid(size, size)
    rng = np.random.default_rng(1472)
    iron = 0.55 * tile_field(rng, u, v, 12) + 0.45 * tile_field(rng, u, v, 48)
    matrix = tile_field(rng, u, v, 211)
    silt = tile_field(rng, u, v, 693)
    coarse_height, coarse_tone = soil_peds(rng, size, 4500, 8, 29)
    fine_height, fine_tone = soil_peds(rng, size, 15300, 2, 8)
    quartz_height, quartz_tone = soil_peds(rng, size, 1300, 3, 10)
    quartz = smoothstep(0.05, 0.66, np.abs(quartz_tone)) * smoothstep(-0.41, -0.13, matrix)
    compaction = smoothstep(-0.52, 0.63, tile_field(rng, u, v, 74))
    height = (1.25 + 0.75 * compaction) * coarse_height + 1.85 * fine_height
    height += 0.72 * quartz_height * quartz + matrix * 0.00065 + silt * 0.00025
    color = np.array([153, 72, 47], dtype=np.float32) + iron[..., None] * [15, 11, 7]
    color += matrix[..., None] * [10, 8, 5] + silt[..., None] * [6, 4, 3]
    color += coarse_tone[..., None] * [39, 26, 17] + fine_tone[..., None] * [33, 23, 15]
    color += quartz[..., None] * [55, 58, 59]
    roughness = 0.84 + 0.051 * matrix + 0.036 * silt + 0.041 * fine_tone - 0.10 * quartz
    return color, roughness, normal_map(height, 2 / size, 2 / size, repeat_v=True)


def spherical_noise(rng, u, v, cells):
    """Sample a volume on a sphere so texture detail stays continuous at the poles."""
    inclination = np.pi * v
    phi = 2 * np.pi * u
    coordinates = [
        (np.sin(inclination) * np.cos(phi) * 0.492 + 0.5) * (cells - 1),
        (np.sin(inclination) * np.sin(phi) * 0.492 + 0.5) * (cells - 1),
        (np.cos(inclination) * 0.492 + 0.5) * (cells - 1),
    ]
    lattice = rng.uniform(-1, 1, (cells, cells, cells)).astype(np.float32)
    return map_coordinates(lattice, coordinates, order=1, mode='nearest')


def felt_fibers(rng, width, height, radius):
    """Sample oriented, gently curling fibers in an approximately surface-metric UV frame."""
    strands = np.zeros((height, width), dtype=np.float32)
    shade = np.zeros_like(strands)
    for _ in range(39000):
        center_x = rng.uniform(0, width)
        center_y = np.arccos(rng.uniform(-0.9998, 0.9998)) * height / np.pi
        local_u = max(2 * np.pi * radius * np.sin(np.pi * center_y / height) / width, 0.000015)
        local_v = np.pi * radius / height
        length = rng.uniform(0.00036, 0.0018)
        radius_of_fiber = rng.uniform(0.000065, 0.00015)
        angle = rng.uniform(0, 2 * np.pi)
        curve = rng.uniform(-0.7, 0.7)
        half_width = int(np.ceil((0.62 * length + radius_of_fiber) / local_u)) + 1
        half_height = int(np.ceil((0.62 * length + radius_of_fiber) / local_v)) + 1
        px = np.arange(int(center_x) - half_width, int(center_x) + half_width + 1)
        py = np.arange(max(0, int(center_y) - half_height), min(height, int(center_y) + half_height + 1))
        dx = (px[None, :] + 0.5 - center_x) * local_u
        dy = (py[:, None] + 0.5 - center_y) * local_v
        along = np.cos(angle) * dx + np.sin(angle) * dy
        across = -np.sin(angle) * dx + np.cos(angle) * dy
        progress = np.clip(along / length, -0.5, 0.5)
        offset = across - curve * length * progress ** 2
        distance = np.hypot(along - progress * length, offset)
        fiber = 1 - smoothstep(0, radius_of_fiber * 1.35, distance)
        indices = np.ix_(py, px % width)
        strands[indices] = np.maximum(strands[indices], fiber)
        shade[indices] += fiber * rng.uniform(-0.48, 0.78)
    return strands, np.clip(shade, -1, 1)


def tennis_maps():
    w, h, radius = 1024, 512, 0.0335
    u, v = grid(w, h)
    rng = np.random.default_rng(6418)
    matting = spherical_noise(rng, u, v, 79)
    tuft = spherical_noise(rng, u, v, 127)
    strand, fiber_tone = felt_fibers(rng, w, h, radius)
    latitude = np.pi * (0.5 - v)
    phase = 4 * np.pi * u + 0.4
    seam_latitude = 0.76 * np.sin(phase)
    tangent = 1.52 * np.cos(phase)
    distance = radius * np.abs(latitude - seam_latitude) / np.hypot(1, tangent / np.cos(seam_latitude))
    irregularity = 0.00012 * tuft
    binding = 1 - smoothstep(0.00064, 0.00110, distance + irregularity)
    groove = 1 - smoothstep(0.00036, 0.00163, distance + irregularity)
    felt_color = np.array([197, 215, 43], dtype=np.float32) + matting[..., None] * [10, 11, 7]
    felt_color += fiber_tone[..., None] * [41, 35, 30] + strand[..., None] * [10, 7, 5]
    rubber_color = np.array([215, 210, 174], dtype=np.float32) + tuft[..., None] * [5, 5, 4]
    color = felt_color * (1 - binding[..., None]) + rubber_color * binding[..., None]
    roughness = 0.90 - 0.27 * binding + 0.07 * matting + 0.028 * strand * (1 - binding)
    nap = (0.000053 * tuft + 0.000081 * strand) * (1 - binding)
    nap = gaussian_filter(nap, 0.55, mode=('nearest', 'wrap'))
    height = nap - 0.00031 * groove
    return color, roughness, normal_map(height, 2 * np.pi * radius / w * np.maximum(np.cos(latitude), 0.09), np.pi * radius / h)


def table_tennis_maps():
    w, h, radius = 512, 256, 0.020
    u, v = grid(w, h)
    rng = np.random.default_rng(2740)
    mold = spherical_noise(rng, u, v, 18)
    micro = spherical_noise(rng, u, v, 118)
    color = np.array([244, 139, 54], dtype=np.float32) + mold[..., None] * [1.1, 1.6, 1.2]
    join = np.exp(-((v - 0.5) * np.pi * radius / 0.00019) ** 2)
    roughness = 0.59 + 0.024 * mold + 0.026 * micro - 0.045 * join
    height = micro * 0.000007 + 0.000006 * join
    return color, roughness, normal_map(height, 2 * np.pi * radius / w * np.maximum(np.sin(np.pi * v), 0.09), np.pi * radius / h)


def normal_map(height, pitch_u, pitch_v, repeat_v=False):
    dh_du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / (2 * pitch_u)
    if repeat_v:
        dh_dv = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / (2 * pitch_v)
    else:
        dh_dv = np.gradient(height, pitch_v, axis=0)
    normals = np.stack([-dh_du, -dh_dv, np.ones_like(height)], axis=-1)
    return normals / np.linalg.norm(normals, axis=-1, keepdims=True) * 127.5 + 127.5


def png(rgb):
    destination = io.BytesIO()
    data = np.rint(np.clip(rgb, 0, 255)).astype(np.uint8)
    Image.fromarray(data).save(destination, format='PNG', compress_level=5)
    return destination.getvalue()


def glb_read(data):
    magic, version, length, json_length, json_type = struct.unpack_from('<4sIIII', data)
    if (magic, version, length, json_type) != (b'glTF', 2, len(data), 0x4E4F534A):
        raise ValueError('expected a complete GLB v2')
    binary_start = 20 + json_length
    binary_length, binary_type = struct.unpack_from('<II', data, binary_start)
    if binary_type != 0x004E4942 or binary_start + 8 + binary_length != len(data):
        raise ValueError('expected a single GLB binary chunk')
    return json.loads(data[20:binary_start]), data[binary_start + 8:]


def glb_write(document, binary):
    encoded = json.dumps(document, separators=(',', ':')).encode()
    encoded += b' ' * (-len(encoded) % 4)
    binary += b'\0' * (-len(binary) % 4)
    header = struct.pack('<4sIIII', b'glTF', 2, 28 + len(encoded) + len(binary), len(encoded), 0x4E4F534A)
    return header + encoded + struct.pack('<II', len(binary), 0x004E4942) + binary


def view_bytes(view, payload):
    start = view.get('byteOffset', 0)
    return payload[start:start + view['byteLength']]


def material_revision(baseline, asset_id, maps):
    model, binary = glb_read(baseline)
    color, roughness, normal = maps
    pbr = model['materials'][0]['pbrMetallicRoughness']
    material = model['materials'][0]
    material['name'] = NAMES[asset_id]
    material['extras'] = {'materialVersion': 2, 'references': REFERENCES[asset_id], 'notes': MATERIAL_NOTES[asset_id]}
    # Pack roughness in G and zero metalness in B. R is neutral so the clay
    # material does not carry a lighting or cavity shadow baked into its maps.
    orm = np.stack([np.full_like(roughness, 255), roughness * 255, np.zeros_like(roughness)], axis=-1)
    maps_by_texture = [
        (pbr['baseColorTexture']['index'], color),
        (pbr['metallicRoughnessTexture']['index'], orm),
        (material['normalTexture']['index'], normal),
    ]
    replacements = {}
    for texture_index, array in maps_by_texture:
        image = model['images'][model['textures'][texture_index]['source']]
        replacements[image['bufferView']] = png(array)
    packed = bytearray()
    for index, view in enumerate(model['bufferViews']):
        original_bytes = view_bytes(view, binary)
        contents = replacements.get(index, original_bytes)
        packed.extend(b'\0' * (-len(packed) % 4))
        view.update(byteOffset=len(packed), byteLength=len(contents))
        packed.extend(contents)
    model['buffers'][0]['byteLength'] = len(packed)
    return glb_write(model, bytes(packed))


def same_geometry(baseline, revision):
    old, old_buffer = glb_read(baseline)
    new, new_buffer = glb_read(revision)
    if any(old.get(key) != new.get(key) for key in ('accessors', 'meshes', 'nodes', 'scenes', 'scene')):
        raise ValueError('a material revision changed the scene or mesh metadata')
    for accessor in old['accessors']:
        index = accessor['bufferView']
        if view_bytes(old['bufferViews'][index], old_buffer) != view_bytes(new['bufferViews'][index], new_buffer):
            raise ValueError(f'a material revision changed accessor buffer view {index}')
    return old['accessors'][old['meshes'][0]['primitives'][0]['attributes']['POSITION']]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('staged', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    files = {entry['archive_file']: entry['sha256'] for asset in json.loads((args.staged / 'manifest.json').read_text())
             for entry in asset['files']}
    checks = {}
    for asset_id, builder in ((CLAY, clay_maps), (TENNIS, tennis_maps), (TABLE_TENNIS, table_tennis_maps)):
        maps = builder()
        asset_checks = {}
        for baseline_path in sorted((args.staged / asset_id).glob('lod*.glb')):
            baseline = baseline_path.read_bytes()
            baseline_hash = hashlib.sha256(baseline).hexdigest()
            if baseline_hash != files[f'{asset_id}/{baseline_path.name}']:
                raise ValueError(f'{baseline_path} does not match its staged SHA-256')
            revision = material_revision(baseline, asset_id, maps)
            bounds = same_geometry(baseline, revision)
            destination = args.output / asset_id / 'v2' / baseline_path.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                if destination.read_bytes() != revision:
                    raise FileExistsError(f'{destination} contains different v2 bytes')
            else:
                destination.write_bytes(revision)
            asset_checks[baseline_path.name] = {
                'baselineSha256': baseline_hash,
                'revisionSha256': hashlib.sha256(revision).hexdigest(),
                'accessorsAndMeshBytesIdentical': True,
                'boundsM': [bounds['min'], bounds['max']],
            }
        checks[asset_id] = {'references': REFERENCES[asset_id], 'notes': MATERIAL_NOTES[asset_id], 'exports': asset_checks}
    (args.output / 'material-checks.json').write_text(json.dumps(checks, indent=2) + '\n')


if __name__ == '__main__':
    main()
