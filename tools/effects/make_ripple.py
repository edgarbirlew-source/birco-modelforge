"""Bake a transparent water ripple flipbook using ModelForge scenery noise."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from recon.scenery.scnlib import fbm

FPS = 24
FRAME_COUNT = 48
COLUMNS = 8
ROWS = FRAME_COUNT // COLUMNS


def ripple(size, seed):
    uv = (np.arange(size) + .5) * (2 / size) - 1
    x, y = np.meshgrid(uv, uv)
    radius = np.hypot(x, y)
    points = np.stack((x.ravel(), y.ravel(), np.zeros(size * size)), axis=1)
    perturbation = fbm(points * 5, oct=3, seed=seed).reshape(radius.shape)
    distance = radius + (perturbation - .5) * .018
    for frame in range(FRAME_COUNT):
        t = frame / (FRAME_COUNT - 1)
        light = np.zeros_like(radius)
        shadow = np.zeros_like(radius)
        for index in range(3):
            age = t - index * .091
            age = max(0, min(1, age))
            amplitude = min(age / .10, 1) * (1 - age) ** 2 * (1 - index * .17)
            front = .04 + .85 * age
            width = .013 + .030 * age
            profile = (distance - front) / width
            light += np.exp(-profile**2) * amplitude
            shadow += np.exp(-((profile + 1.20) / .9) ** 2) * amplitude * .46
        fade = np.clip((.91 - radius) / .09, 0, 1) ** 2
        fade *= min((1 - t) * 7, 1)
        alpha = np.clip((light + shadow) * fade * .83, 0, 1)
        glint = light / np.maximum(1e-12, light + shadow)
        color = np.array([.15, .24, .31]) + glint[..., None] * np.array([.78, .72, .67])
        rgba = np.concatenate((color, alpha[..., None]), axis=-1)
        pixels = np.rint(rgba * 255).astype(np.uint8)
        pixels[pixels[..., 3] == 0] = 0
        yield pixels


def bake(destination, seed):
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".ripple-build-", dir=destination.parent) as temp:
        staging = Path(temp) / destination.name
        staging.mkdir()
        tiers = {}
        for tier, size in (("desktop", 144), ("mobile", 64)):
            filename = f"water-ripple-{tier}.png"
            atlas = Image.new("RGBA", (COLUMNS * size, ROWS * size))
            for index, image in enumerate(ripple(size, seed)):
                atlas.paste(Image.fromarray(image), ((index % COLUMNS) * size, (index // COLUMNS) * size))
            path = staging / filename
            atlas.save(path, compress_level=9)
            data = path.read_bytes()
            tiers[tier] = {
                "file": filename, "sha256": sha256(data).hexdigest(),
                "bytes": len(data), "frame_pixels": size,
            }
        manifest = {
            "format": "modelforge-effect-flipbook/1",
            "id": "vfx-water-impact-ripple",
            "version": 1,
            "status": "unreviewed_candidate",
            "source": "Original ModelForge CPU recipe. No third-party source assets.",
            "rights": "pending_owner_review",
            "mode": "baked_flipbook",
            "loop": True,
            "seed": seed,
            "frames": FRAME_COUNT,
            "fps": FPS,
            "columns": COLUMNS,
            "rows": ROWS,
            "duration_s": FRAME_COUNT / FPS,
            "order": "row-major, starting top left",
            "color_space": "sRGB",
            "alpha": "straight",
            "tiers": tiers,
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        staging.rename(destination)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--seed", type=int, default=2863)
    options = parser.parse_args()
    bake(options.destination, options.seed)
