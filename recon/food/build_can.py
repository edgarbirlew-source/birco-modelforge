"""Build two LODs of an original blank 355 mL can with the ModelForge scenery exporter."""
import argparse
import io
import math
from pathlib import Path

import numpy as np
from PIL import Image

from scnlib import Kit, Part, s2l

ID = "food-beverage-can-355ml-standard"
HEIGHT_MM, BODY_RADIUS_MM, BASE_RADIUS_MM, NECK_RADIUS_MM = 122.22, 33.05, 24.0, 26.2
# Diameters and height come from the reference. The intermediate profile is an authored shape.
CAN_PROFILE = [
    (0, 8.4), (5, 8.1), (11, 7.4), (17, 5.6), (21, 3.2), (22.8, 1.1),
    (23.4, 0.2), (BASE_RADIUS_MM, 0), (24.7, 0.2), (25.4, 1), (26.6, 2.7),
    (29, 4.5), (31.4, 6.1), (32.5, 7.2), (BODY_RADIUS_MM, 8.9),
    (BODY_RADIUS_MM, 26), (BODY_RADIUS_MM, 47), (BODY_RADIUS_MM, 68),
    (BODY_RADIUS_MM, 89), (BODY_RADIUS_MM, 104), (32.98, 107.1),
    (32.6, 109.0), (31.9, 110.6), (30.8, 112.5), (29.3, 114.3),
    (28, 116.2), (27.15, 117.8), (NECK_RADIUS_MM, 119.2), (26.7, 119.6),
    (27.7, 119.9), (28.2, 120.7), (28.2, 121.55), (27.8, HEIGHT_MM),
    (26.75, HEIGHT_MM), (26.25, 121.75), (25.6, 120.65), (24.9, 119.95),
    (24.4, 118.85), (23.7, 118.5), (22.9, 118.6), (22.3, 119.1), (21.6, 119.35),
    (16, 119.4), (10, 119.45), (5, 119.45), (0, 119.45),
]


def turned(part, profile, segments, scale=(1, 1), shift_z=0):
    rings = []
    for row, (radius, y) in enumerate(profile):
        before = np.array(profile[max(row - 1, 0)])
        after = np.array(profile[min(row + 1, len(profile) - 1)])
        dr, dy = after - before
        if radius == 0:
            cap = part.v((0, y / 1000, shift_z / 1000), (0, -np.sign(dr), 0), (1, 1, 1), (0.5, y / HEIGHT_MM))
            rings.append([cap] * (segments + 1))
            continue
        ring = []
        for i in range(segments + 1):
            u = i / segments
            angle = math.tau * u
            c, s = math.cos(angle), math.sin(angle)
            ring.append(part.v((scale[0] * radius * c / 1000, y / 1000, (scale[1] * radius * s + shift_z) / 1000),
                               (dy * c / scale[0], -dr, dy * s / scale[1]), (1, 1, 1), (u, y / HEIGHT_MM)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(segments):
            if a[i] != a[i + 1]:
                part.tri(a[i], b[i + 1], a[i + 1])
            if b[i] != b[i + 1]:
                part.tri(a[i], b[i], b[i + 1])


def metal_texture():
    u, v = np.mgrid[:256, :256] / 256
    color = np.round(192 + 3 * np.sin(math.tau * 3 * u) * np.cos(math.tau * 2 * v)
                     + 2 * np.sin(math.tau * (47 * u + 19 * v)) + np.cos(math.tau * 83 * v))
    memory = io.BytesIO()
    Image.fromarray(np.repeat(color.astype("uint8")[..., None], 3, axis=2)).save(memory, format="PNG")
    return memory.getvalue()


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    texture = metal_texture()
    (out / "aluminium-base-color.png").write_bytes(texture)
    for lod, cuts in enumerate((96, 32)):
        can = Part("can_shell", "satin_aluminium")
        tab = Part("pull_tab", "satin_aluminium")
        rivet = Part("rivet", "satin_aluminium")
        score = Part("sealed_score", "scored_aluminium")
        turned(can, CAN_PROFILE, cuts)
        tab_profile = [(6.1, 120.10), (7, 120.10), (7.4, 120.30), (7.4, 121.03),
                       (7.1, 121.30), (6.8, 121.42), (6.0, 121.42), (5.65, 121.2),
                       (5.6, 120.5), (5.75, 120.2), (6.1, 120.10)]
        turned(tab, tab_profile, cuts // 2, scale=(1.24, 1.78), shift_z=4.7)
        turned(rivet, [(0, 119.44), (2.1, 119.44), (2.2, 121.0), (1.84, 121.27), (0, 121.27)],
               cuts // 2, shift_z=-7.30)
        turned(score, [(4.88, 119.38), (5.13, 119.38), (5.11, 119.51), (4.91, 119.51), (4.88, 119.38)],
               cuts // 2, scale=(.97, 1.25), shift_z=-14.9)
        score.C = [s2l(0x8d9297)] * score.n
        kit = Kit(ID)
        kit.mat("satin_aluminium", rough=.42, metal=1, tex=texture)
        kit.mat("scored_aluminium", rough=.56, metal=1, tex=texture)
        kit.variant(ID, (0, 0, 0), [[can, tab, rivet, score]], extras={
            "lod": lod, "body_diameter_m": BODY_RADIUS_MM * 2 / 1000, "height_m": HEIGHT_MM / 1000,
            "base_diameter_m": BASE_RADIUS_MM * 2 / 1000, "authored_tab_pivot_m": [0, .1205, -.0073],
        })
        kit.write(out / f"lod{lod}.glb")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
