"""Audit the flipbook files, alpha boundaries and outward wave motion."""
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

PACK = Path(__file__).resolve().parents[1] / "host/public/effects/water_ripple_v1"


class RipplePackTest(unittest.TestCase):
    def test_flipbook(self):
        manifest = json.loads((PACK / "manifest.json").read_text())
        self.assertEqual(manifest["status"], "unreviewed_candidate")
        self.assertEqual(manifest["alpha"], "straight")
        self.assertEqual(manifest["columns"] * manifest["rows"], manifest["frames"])
        self.assertEqual(manifest["frames"] / manifest["fps"], manifest["duration_s"])
        self.assertEqual(set(manifest["tiers"]), {"desktop", "mobile"})

        for name, tier in manifest["tiers"].items():
            with self.subTest(tier=name):
                path = PACK / tier["file"]
                raw = path.read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), tier["sha256"])
                self.assertEqual(len(raw), tier["bytes"])
                size = tier["frame_pixels"]
                with Image.open(path) as image:
                    self.assertEqual(image.mode, "RGBA")
                    self.assertEqual(image.size, (size * manifest["columns"], size * manifest["rows"]))
                    pixels = np.asarray(image).copy()
                frames = pixels.reshape(
                    manifest["rows"], size, manifest["columns"], size, 4,
                ).transpose(0, 2, 1, 3, 4).reshape(manifest["frames"], size, size, 4)
                alpha = frames[..., 3]
                self.assertTrue(np.array_equal(frames[0], frames[-1]))
                self.assertFalse(alpha[0].any())
                self.assertFalse(alpha[:, (0, -1), :].any())
                self.assertFalse(alpha[:, :, (0, -1)].any())
                self.assertFalse(frames[alpha == 0].any())
                self.assertTrue(alpha[1:-1].any(axis=(1, 2)).all())
                self.assertGreater(alpha.max(), 120)

                coordinates = np.arange(size) - (size - 1) / 2
                radius = np.hypot(coordinates[:, None], coordinates)
                first = np.average(radius, weights=alpha[10])
                later = np.average(radius, weights=alpha[25])
                # The leading ring advances 0.136 of the frame width here.
                # The opacity centroid lags because the trailing rings brighten.
                self.assertGreater(later - first, size * .10)


if __name__ == "__main__":
    unittest.main()
