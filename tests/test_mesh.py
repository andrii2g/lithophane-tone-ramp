import unittest
from math import inf, nan
from pathlib import Path

from lithophane import load_grayscale, thickness_map
from mesh import build_mesh

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class PanelTests(unittest.TestCase):
    def test_two_by_two_grid_preserves_image_orientation(self):
        mesh = build_mesh([[1, 2], [3, 4]], width=10)
        self.assertCountEqual(
            mesh.vertices,
            [
                (0, 10, 1),
                (10, 10, 2),
                (0, 0, 3),
                (10, 0, 4),
                (0, 10, 0),
                (10, 10, 0),
                (0, 0, 0),
                (10, 0, 0),
            ],
        )
        self.assertEqual(len(mesh.triangles), 12)

    def test_surfaces_and_walls_share_vertices(self):
        mesh = build_mesh(thickness_map(load_grayscale(SAMPLES / "checkerboard.png")))
        self.assertEqual(len(mesh.vertices), 4608)
        self.assertEqual(len(set(mesh.vertices)), 4608)
        self.assertEqual(len(mesh.triangles), 9212)
        self.assertEqual({v for face in mesh.triangles for v in face}, set(range(4608)))
        front = back = sides = 0
        for face in mesh.triangles:
            points = [mesh.vertices[index] for index in face]
            if all(z > 0 for _, _, z in points):
                front += 1
            elif all(z == 0 for _, _, z in points):
                back += 1
            else:
                sides += 1
                self.assertTrue(
                    any({p[axis] for p in points} in ({0}, {48}) for axis in (0, 1))
                )
        self.assertEqual((front, back, sides), (4418, 4418, 376))

    def test_custom_width_changes_spacing_only(self):
        mesh = build_mesh([[1.5] * 3 for _ in range(3)], width=60)
        self.assertEqual({x for x, _, _ in mesh.vertices}, {0, 30, 60})
        self.assertEqual({y for _, y, _ in mesh.vertices}, {0, 30, 60})
        self.assertEqual({z for _, _, z in mesh.vertices}, {0, 1.5})

    def test_invalid_dimensions(self):
        for width in [0, -1, nan, inf]:
            with self.subTest(width=width), self.assertRaises(ValueError):
                build_mesh([[1, 2], [3, 4]], width)
        for grid in [[], [[1]], [[1, 2], [3]], [[1, 0], [2, 3]], [[1, inf], [2, 3]]]:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                build_mesh(grid)
