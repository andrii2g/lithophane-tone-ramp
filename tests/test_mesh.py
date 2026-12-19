import unittest
from math import inf, nan
from pathlib import Path

from lithophane import load_grayscale, thickness_map
from mesh import Mesh, build_mesh, validate_mesh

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


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.panel = build_mesh([[1, 2], [3, 4]], width=10)

    def test_all_sample_meshes_are_closed(self):
        for sample in ("ramp", "gradient", "checkerboard", "silhouette"):
            with self.subTest(sample=sample):
                heights = thickness_map(load_grayscale(SAMPLES / f"{sample}.png"))
                mesh = build_mesh(heights)
                stats = validate_mesh(mesh)
                self.assertEqual(stats.edges, 13818)
                self.assertGreater(stats.volume, 0)
                if sample == "ramp":
                    self.assertAlmostEqual(stats.volume, 48 * 48 * 2)

    def test_constant_height_volume(self):
        for n, width, height in [(2, 10, 1), (7, 56, 0.8), (48, 48, 3.2)]:
            with self.subTest(n=n):
                mesh = build_mesh([[height] * n for _ in range(n)], width)
                self.assertAlmostEqual(validate_mesh(mesh).volume, width**2 * height)

    def test_missing_face_leaves_open_edges(self):
        self.panel.triangles.pop()
        with self.assertRaisesRegex(ValueError, "open edge"):
            validate_mesh(self.panel)

    def test_duplicate_face_creates_non_manifold_edges(self):
        self.panel.triangles.append(self.panel.triangles[0])
        with self.assertRaisesRegex(ValueError, "non-manifold"):
            validate_mesh(self.panel)

    def test_flipped_face_breaks_winding(self):
        a, b, c = self.panel.triangles[0]
        self.panel.triangles[0] = (a, c, b)
        with self.assertRaisesRegex(ValueError, "winding"):
            validate_mesh(self.panel)

    def test_inside_out_shell_has_negative_volume(self):
        self.panel.triangles = [(a, c, b) for a, b, c in self.panel.triangles]
        with self.assertRaisesRegex(ValueError, "signed volume"):
            validate_mesh(self.panel)

    def test_invalid_faces(self):
        for face, error in [((0, 1, 1), "degenerate"), ((0, 1, -1), "invalid vertex")]:
            self.panel.triangles[0] = face
            with self.subTest(face=face), self.assertRaisesRegex(ValueError, error):
                validate_mesh(self.panel)

    def test_two_closed_shells_are_not_one_panel(self):
        vertices = self.panel.vertices
        offset = len(vertices)
        shifted = [(x + 20, y, z) for x, y, z in vertices]
        faces = self.panel.triangles
        second = [(a + offset, b + offset, c + offset) for a, b, c in faces]
        with self.assertRaisesRegex(ValueError, "disconnected"):
            validate_mesh(Mesh(vertices + shifted, faces + second))
