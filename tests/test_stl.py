import math
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from lithophane import load_grayscale, thickness_map
from mesh import Mesh, build_mesh, validate_mesh
from stl import write_stl


RAMP = Path(__file__).resolve().parents[1] / "samples" / "ramp.png"


class BinaryStlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with load_grayscale(RAMP) as image:
            mesh = build_mesh(thickness_map(image))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "ramp.stl"
            write_stl(path, mesh)
            cls.data = path.read_bytes()

    def test_binary_layout(self):
        (count,) = struct.unpack_from("<I", self.data, 80)
        self.assertEqual(count, 9212)
        self.assertEqual(len(self.data), 84 + 50 * count)
        for record in struct.iter_unpack("<12fH", self.data[84:]):
            self.assertEqual(record[-1], 0)

    def test_unrepresentable_geometry_is_rejected_before_opening_output(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.stl"
            for width in (1e-50, 1e50):
                mesh = build_mesh([[1, 1], [1, 1]], width=width)
                with self.subTest(width=width), self.assertRaises(ValueError):
                    write_stl(path, mesh)
                self.assertFalse(path.exists())

    def test_unit_normals_follow_serialized_vertex_order(self):
        for record in struct.iter_unpack("<12fH", self.data[84:]):
            a, b, c = record[3:6], record[6:9], record[9:12]
            ux, uy, uz = (p - q for p, q in zip(b, a))
            vx, vy, vz = (p - q for p, q in zip(c, a))
            cross = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            length = math.hypot(*cross)
            self.assertGreater(length, 0)
            for actual, component in zip(record[:3], cross):
                self.assertAlmostEqual(actual, component / length, places=5)

    def test_exported_ramp_is_closed_and_preserves_all_samples(self):
        # STL repeats vertices. Only identical on-disk coordinates share an index.
        indices = {}
        triangles = []
        for record in struct.iter_unpack("<12fH", self.data[84:]):
            points = (record[3:6], record[6:9], record[9:12])
            triangles.append(tuple(indices.setdefault(p, len(indices)) for p in points))

        self.assertEqual(len(indices), 4608)
        validate_mesh(Mesh(list(indices), triangles))

        # Each XY location must have a flat back and the expected front height.
        heights = (3.2, 2.4, 1.6, 0.8)
        expected = (
            (col * 48 / 47, row * 48 / 47, z)
            for col in range(48)
            for row in range(48)
            for z in (0, heights[col // 12])
        )
        for actual, target in zip(sorted(indices), expected, strict=True):
            self.assertLess(math.dist(actual, target), 0.00001)
