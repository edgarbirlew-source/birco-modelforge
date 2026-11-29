"""Build the rounded Type 2 tennis-ball seam from exact staged v2 exports.

Run with the directory containing revise_clay_and_balls.py on PYTHONPATH.
This material-only update produces a separate v3 for every staged LOD.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

import revise_clay_and_balls as baseline


V2_HASHES = {
    'lod0.glb': '9100cf95ff7ccce6eca3c8c78e6e9c8f78e268f6a94c47739316524905b40f9e',
    'lod1.glb': 'd38d4cb7d3d91771cfbdc979e8f7d95d085577d78a3683085623ea1579b9e457',
}
RADIUS_M = 0.0335


def sphere_positions(longitude, latitude):
    latitude_radius = np.cos(latitude)
    return np.stack([
        latitude_radius * np.cos(longitude),
        latitude_radius * np.sin(longitude),
        np.sin(latitude),
    ], axis=-1)


def rounded_seam_distance(u, latitude):
    """Use a closed periodic curve and a constant physical-width distance field."""
    longitude = 2 * np.pi * np.arange(16384, dtype=np.float64) / 16384
    phase = 2 * longitude + 0.4
    # The third harmonic opens up the four tight turning regions. Opposite
    # latitude lobes stay symmetric so the two panels are still the same shape.
    center_latitude = 0.755 * np.sin(phase) + 0.056 * np.sin(3 * phase)
    curve = sphere_positions(longitude, center_latitude)
    surface = sphere_positions(2 * np.pi * u, latitude)
    chord, _ = cKDTree(curve).query(
        surface, distance_upper_bound=0.0021 / RADIUS_M, workers=2,
    )
    return (2 * RADIUS_M * np.arcsin(np.minimum(chord / 2, 1))).astype(np.float32)


def revised_maps():
    width, height = 1024, 512
    u, v = baseline.grid(width, height)
    rng = np.random.default_rng(6418)
    matting = baseline.spherical_noise(rng, u, v, 79)
    tuft = baseline.spherical_noise(rng, u, v, 127)
    strand, fiber_tone = baseline.felt_fibers(rng, width, height, RADIUS_M)
    latitude = np.pi * (0.5 - v)
    distance = rounded_seam_distance(u, latitude)
    irregularity = 0.00012 * tuft
    binding = 1 - baseline.smoothstep(0.00064, 0.00110, distance + irregularity)
    groove = 1 - baseline.smoothstep(0.00036, 0.00163, distance + irregularity)

    # Reuse the v2 seed, felt distributions, optical values and groove depth.
    felt_color = np.array([197, 215, 43], dtype=np.float32) + matting[..., None] * [10, 11, 7]
    felt_color += fiber_tone[..., None] * [41, 35, 30] + strand[..., None] * [10, 7, 5]
    rubber_color = np.array([215, 210, 174], dtype=np.float32) + tuft[..., None] * [5, 5, 4]
    color = felt_color * (1 - binding[..., None]) + rubber_color * binding[..., None]
    roughness = 0.90 - 0.27 * binding + 0.07 * matting + 0.028 * strand * (1 - binding)
    nap = (0.000053 * tuft + 0.000081 * strand) * (1 - binding)
    nap = gaussian_filter(nap, 0.55, mode=('nearest', 'wrap'))
    surface_height = nap - 0.00031 * groove
    pitch_u = 2 * np.pi * RADIUS_M / width * np.maximum(np.cos(latitude), 0.09)
    normal = baseline.normal_map(surface_height, pitch_u, np.pi * RADIUS_M / height)

    old_latitude = 0.76 * np.sin(4 * np.pi * u + 0.4)
    old_tangent = 1.52 * np.cos(4 * np.pi * u + 0.4)
    old_distance = RADIUS_M * np.abs(latitude - old_latitude) / np.hypot(1, old_tangent / np.cos(old_latitude))
    # Margin includes derivative and Gaussian support surrounding both grooves.
    outside_both_seams = (distance > 0.0026) & (old_distance > 0.0026)
    return (color, roughness, normal), outside_both_seams


def decoded_images(glb):
    model, binary = baseline.glb_read(glb)
    return [
        np.asarray(Image.open(io.BytesIO(baseline.view_bytes(model['bufferViews'][image['bufferView']], binary))))
        for image in model['images']
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('v2', type=Path, help='Directory containing the two exact v2 GLBs')
    parser.add_argument('output', type=Path, help='Directory in which to create the asset/v3 folder')
    args = parser.parse_args()
    maps, outside_both_seams = revised_maps()
    output = args.output / baseline.TENNIS / 'v3'
    output.mkdir(parents=True, exist_ok=True)
    reports = {}
    for lod, expected_sha in V2_HASHES.items():
        old = (args.v2 / lod).read_bytes()
        if hashlib.sha256(old).hexdigest() != expected_sha:
            raise ValueError(f'{lod} is not the expected v2 export')
        revised = baseline.material_revision(old, baseline.TENNIS, maps)
        model, binary = baseline.glb_read(revised)
        material = model['materials'][0]
        material['name'] = 'Optic-yellow fine felt with rounded bonded seam'
        material['extras'].update(
            materialVersion=3,
            notes='Continuous rounded bonded seam at a uniform surface width. Fine felt retained from v2.',
        )
        new = baseline.glb_write(model, binary)
        bounds = baseline.same_geometry(old, new)
        for original_image, revised_image in zip(decoded_images(old), decoded_images(new), strict=True):
            if np.any(original_image[outside_both_seams] != revised_image[outside_both_seams]):
                raise ValueError(f'{lod} changed a felt texel outside the two seam regions')
        path = output / lod
        if path.exists() and path.read_bytes() != new:
            raise FileExistsError(f'{path} already contains a different version')
        if not path.exists():
            path.write_bytes(new)
        reports[lod] = {
            'v2Sha256': expected_sha,
            'v3Sha256': hashlib.sha256(new).hexdigest(),
            'positionBoundsM': [bounds['min'], bounds['max']],
            'geometryAndSceneIdentical': True,
            'texelsOutsideSeamIdentical': int(outside_both_seams.sum()),
        }
    (args.output / 'tennis-v3-checks.json').write_text(json.dumps(reports, indent=2) + '\n')


if __name__ == '__main__':
    main()
