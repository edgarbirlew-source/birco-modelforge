"""CPU checks for the material albedo path (leather sheen, frosted glass, blotch flatten, clean sphere)."""
import json, os, struct, sys, tempfile, unittest
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine', 'materials'))
import derive_pbr as d


def voronoi(n=256, seed=0):
    rng = np.random.default_rng(seed)
    pts = rng.random((36, 2)) * n
    yy, xx = np.mgrid[0:n, 0:n]
    lab = ((yy[..., None] - pts[:, 1]) ** 2 + (xx[..., None] - pts[:, 0]) ** 2).argmin(-1)
    cols = 0.25 + 0.7 * rng.random((36, 3))
    # strong yellow / blue cells like the failed frosted-glass albedo
    cols[::2] = [0.85, 0.78, 0.25]
    cols[1::2] = [0.25, 0.4, 0.85]
    return cols[lab]


def mid_blotch_field(n=256, cell=16, amp=0.7, seed=0):
    """Mid-frequency luma/chroma mottling at the scale PFX-M06 measures (12 px at 1k)."""
    lum = 0.5 + amp * (d.wrap_noise(n, n, cell, seed) - 0.5)
    cy = 0.25 * (d.wrap_noise(n, n, cell * 1.4, seed + 1) - 0.5)
    cb = 0.25 * (d.wrap_noise(n, n, cell * 1.2, seed + 2) - 0.5)
    return np.clip(np.stack([lum + cy, lum, lum + cb], -1), 0, 1)


class DerivePbrTest(unittest.TestCase):
    def test_leather_not_matte_fabric(self):
        img = Image.fromarray((np.clip(np.full((128, 128, 3), [0.42, 0.28, 0.18]) + 0.04 * np.random.default_rng(1).random((128, 128, 3)), 0, 1) * 255).astype(np.uint8))
        maps, flags, _ = d.derive(img, 'fabric', 'Brown Leather hide', '1k', 1.0, name='Brown Leather')
        self.assertEqual(flags['kind'], 'leather')
        self.assertFalse(flags['subsurface'])
        r = maps['roughness']
        self.assertGreaterEqual(float(r.min()), 0.12)
        self.assertLessEqual(float(r.max()), 0.40)
        self.assertLess(float(r.mean()), 0.32)

    def test_frosted_glass_transmission_and_roughness(self):
        img = Image.fromarray((voronoi(128) * 255).astype(np.uint8))
        maps, flags, _ = d.derive(img, 'glass', 'Frosted Glass panel', '1k', 1.0, name='Frosted Glass')
        self.assertEqual(flags['kind'], 'glass')
        self.assertTrue(flags['transmission'])
        r = maps['roughness']
        self.assertGreater(float(r.mean()), 0.45)  # not clear-glass 0.05
        self.assertLess(float(r.mean()), 0.85)
        glb = d.preview_glb({k: (v if v.ndim == 2 or v.shape[0] == 1024 else d.resize_f(v, 1024)) for k, v in maps.items()}, 1.0, 'Frosted Glass', flags)
        self.assertIn(b'KHR_materials_transmission', glb)
        self.assertIn(b'KHR_materials_volume', glb)

    def test_voronoi_blotch_drops(self):
        # cell edges alone are a thin band, so PFX-M06 (12 px blur) is measured on mid-size mottling
        rgb = mid_blotch_field()
        before = d.mid_blotch(rgb, 12)
        after = d.even_albedo(rgb, 'glass', 'frosted glass')
        self.assertGreater(before, 0.09)
        self.assertLess(d.mid_blotch(after, 12), 0.08)
        self.assertLess(d.mid_blotch(after, 12), before * 0.2)
        # flatten_cells still runs on a cracked mosaic when the name says frosted
        cells = voronoi(128)
        flat = d.even_albedo(cells, 'glass', 'frosted glass')
        self.assertLess(float(np.std(flat.reshape(-1, 3), axis=0).mean()), float(np.std(cells.reshape(-1, 3), axis=0).mean()) * 0.5)

    def test_leather_preview_has_clearcoat(self):
        img = Image.fromarray(np.full((64, 64, 3), 90, np.uint8))
        maps, flags, _ = d.derive(img, 'leather', '', '1k', 1.0, name='Brown Leather')
        glb = d.preview_glb({k: d.resize_f(v, 1024) if (v.ndim == 2 and v.shape[0] != 1024) or (v.ndim == 3 and v.shape[0] != 1024) else v for k, v in maps.items()}, 1.0, 'Brown Leather', flags)
        self.assertIn(b'KHR_materials_clearcoat', glb)

    def test_sphere_still_clean(self):
        P, N, UV, I = d.sphere_plane(1.0)
        self.assertEqual(len(I) // 3, 16130)
        tris = P[I.reshape(-1, 3)]
        e1 = tris[:, 1] - tris[:, 0]
        e2 = tris[:, 2] - tris[:, 0]
        area = np.linalg.norm(np.cross(e1, e2), axis=1) * 0.5
        self.assertEqual(int((area < 1e-12).sum()), 0)

    def test_even_albedo_keeps_tiling(self):
        rng = np.random.default_rng(2)
        rgb = 0.4 + 0.2 * rng.random((256, 256, 3))
        rgb = d.make_tileable(rgb)
        out = d.even_albedo(rgb, 'stone', 'polished granite')
        self.assertLess(d.seam_error(out), 1.6)

    def test_polished_stone_is_glossy_and_flat(self):
        rng = np.random.default_rng(4)
        img = Image.fromarray((np.clip(0.45 + 0.2 * rng.random((128, 128, 3)), 0, 1) * 255).astype(np.uint8))
        maps, flags, _ = d.derive(img, 'stone', 'Polished Granite slab', '1k', 1.0, name='Polished Granite')
        self.assertTrue(flags['polished'])
        self.assertLess(float(maps['roughness'].mean()), 0.25)
        self.assertLessEqual(float(maps['roughness'].max()), 0.28)
        # weaker bump than a raw stone (normal Z closer to 1)
        z = maps['normal'][..., 2]
        self.assertGreater(float(z.mean()), 0.85)
        glb = d.preview_glb({k: d.resize_f(v, 1024) if v.shape[0] != 1024 else v for k, v in maps.items()}, 1.0, 'Polished Granite', flags)
        self.assertIn(b'KHR_materials_clearcoat', glb)

    def test_sphere_uv_seam_is_at_the_back(self):
        P, N, UV, I = d.sphere_plane(1.0)
        Ps, UVs = P[4:], UV[4:]  # skip the floor plane
        period = 2 * 3.1415926535 * 0.5 / 1.0  # 2π r / tile_m
        # equator front (+X): not at the wrap
        front = (Ps[:, 0] > 0.45) & (np.abs(Ps[:, 1] - 0.5) < 0.12)
        self.assertTrue(front.any())
        u = np.mod(UVs[front, 0], period)
        self.assertTrue(np.all(np.abs(u - 0.5 * period) < 0.12 * period))
        # equator back (-X): at the wrap (0 or period)
        back = (Ps[:, 0] < -0.45) & (np.abs(Ps[:, 1] - 0.5) < 0.12)
        self.assertTrue(back.any())
        wrap = np.minimum(np.mod(UVs[back, 0], period), period - np.mod(UVs[back, 0], period))
        self.assertLess(float(np.median(wrap)), 0.12)


if __name__ == '__main__':
    unittest.main()
