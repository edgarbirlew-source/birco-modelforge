"""Regression coverage for inactive mouth vertices and closed-jaw throat normals."""

import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'recon' / 'creatures_v2'))
from mouth_export import mouth_surface, throat_rest_normals
from write import write_glb


class CreatureMouthExportTest(unittest.TestCase):
    def test_material_exports_only_the_vertices_it_draws(self):
        positions = np.array([[0., 0., 0.], [1., 0., 0.], [0., 4., 0.], [0., 1., 0.]])
        normals = np.array([[0., 0., 1.], [0., 0., 1.], [0., 0., 0.], [0., 0., 1.]])
        jaw = np.array([0., .2, .7, 1.])
        part = mouth_surface('mouth', positions, np.array([[0, 1, 3]]), normals, jaw)
        np.testing.assert_array_equal(part['F'], [[0, 1, 2]])
        np.testing.assert_array_equal(part['P'], positions[[0, 1, 3]])
        np.testing.assert_array_equal(part['attrs']['_JAW'], jaw[[0, 1, 3]])
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'mouth.glb'
            write_glb(path, [part])
            data = path.read_bytes()
        json_size = struct.unpack_from('<I', data, 12)[0]
        gltf = json.loads(data[20:20 + json_size])
        primitive = gltf['meshes'][0]['primitives'][0]
        normal_accessor = gltf['accessors'][primitive['attributes']['NORMAL']]
        self.assertEqual(normal_accessor['count'], 3)

    def test_closed_corner_inherits_the_nearest_normal(self):
        positions = np.array([[0., 0., 0.], [0., 0., 0.], [2., 1., 0.]])
        normals = np.array([[0., 0., 1.], [0., 0., 0.], [0., 1., 0.]])
        repaired = throat_rest_normals(positions, normals)
        np.testing.assert_array_equal(repaired, [[0., 0., 1.], [0., 0., 1.], [0., 1., 0.]])
        np.testing.assert_array_equal(normals[1], [0., 0., 0.])

    def test_fully_closed_throat_faces_forward(self):
        positions = np.zeros((3, 3))
        np.testing.assert_array_equal(throat_rest_normals(positions, positions), [[0., 0., 1.]] * 3)


if __name__ == '__main__':
    unittest.main()
