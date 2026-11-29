"""Validate image integrity and repeatable UVs in the ModelForge surface packs."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "library/materials/surfaces_v1"
sys.path.insert(0, str(ROOT))
from recon.scenery.scnlib import fbm


class SurfacePackTest(unittest.TestCase):
    def test_noise_repeats_on_all_axes(self):
        points = np.array([[.2, 1.7, -2.8], [10.4, -.8, .3], [3.91, 6.11, .06]])
        period = (7, 12, 3)
        initial = fbm(points, oct=3, seed=316, period=period)
        for shift in np.diag(period):
            np.testing.assert_allclose(initial, fbm(points + shift, oct=3, seed=316, period=period))

    def test_maps(self):
        manifest = json.loads((PACK / "manifest.json").read_text())
        self.assertEqual(manifest["status"], "unreviewed_candidate")
        self.assertEqual(manifest["specimen_dimensions"], "unknown")
        self.assertEqual(manifest["tile_scale_provenance"], "authored_design")
        self.assertEqual({entry["id"] for entry in manifest["assets"]}, {
            "mat-concrete-cast", "mat-steel-brushed",
        })

        for asset in manifest["assets"]:
            self.assertEqual(set(asset["tiers"]), {"512", "256"})
            for size, textures in asset["tiers"].items():
                self.assertEqual(set(textures), {"base_color", "normal", "orm", "height"})
                for kind, record in textures.items():
                    with self.subTest(material=asset["id"], tier=size, map=kind):
                        path = PACK / asset["id"] / size / record["file"]
                        raw = path.read_bytes()
                        self.assertEqual(record["bytes"], len(raw))
                        self.assertEqual(record["sha256"], hashlib.sha256(raw).hexdigest())
                        with Image.open(path) as image:
                            self.assertEqual(image.size, (int(size), int(size)))
                            self.assertEqual(image.format, "PNG")
                            data = np.asarray(image).copy()
                        self.assertEqual(record["bit_depth"], 16 if kind == "height" else 8)
                        self.assertEqual(raw[24], record["bit_depth"], "PNG header bit depth")
                        self.assertEqual(record["color_space"], "sRGB" if kind == "base_color" else "linear")
                        self.assertGreater(data.max(), data.min())
                        self.assertEqual(data.ndim, 2 if kind == "height" else 3)
                        if kind == "orm":
                            self.assertTrue(np.all(data[..., 2] == asset["metallic"] * 255))
                            self.assertTrue(np.all(data[..., 1] > 0))
                        if kind == "normal":
                            normals = data.astype(float) / 127.5 - 1
                            lengths = np.linalg.norm(normals, axis=-1)
                            self.assertTrue(np.all(np.abs(lengths - 1) < .007))
                            self.assertTrue(np.all(normals[..., 2] > 0))
                        self.check_seam(data.astype(float))

    def check_seam(self, data):
        for axis in (0, 1):
            edges = np.abs(np.take(data, 0, axis=axis) - np.take(data, -1, axis=axis))
            interior = np.abs(np.diff(data, axis=axis))
            self.assertLessEqual(edges.mean(), max(1, 1.65 * interior.mean()))
            self.assertLessEqual(
                np.percentile(edges, 95), max(1, 1.8 * np.percentile(interior, 95))
            )


if __name__ == "__main__":
    unittest.main()
