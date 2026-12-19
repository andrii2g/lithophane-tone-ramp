import unittest
from math import inf, nan
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, UnidentifiedImageError

from lithophane import load_grayscale, thickness_map

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class ThicknessTests(unittest.TestCase):
    def test_ramp_has_four_twelve_column_bands(self):
        heights = thickness_map(load_grayscale(SAMPLES / "ramp.png"))
        self.assertEqual(len(heights), 48)
        for row in heights:
            self.assertEqual(len(row), 48)
            for x, value in enumerate(row):
                self.assertAlmostEqual(value, (3.2, 2.4, 1.6, 0.8)[x // 12])

    def test_gradient_decreases_across_each_row(self):
        heights = thickness_map(load_grayscale(SAMPLES / "gradient.png"))
        for row in heights:
            self.assertTrue(all(a > b for a, b in zip(row, row[1:])))

    def test_uniform_images_keep_absolute_brightness(self):
        for gray, expected in [(0, 3.5), (153, 1.7), (255, 0.5)]:
            image = Image.new("L", (48, 48), gray)
            for row in thickness_map(image, 0.5, 3.5):
                for value in row:
                    self.assertAlmostEqual(value, expected)

    def test_rejects_invalid_thickness_limits(self):
        image = Image.new("L", (48, 48))
        for limits in [(0, 1), (-1, 1), (1, 1), (2, 1), (nan, 1), (1, inf)]:
            with self.subTest(limits=limits), self.assertRaises(ValueError):
                thickness_map(image, *limits)

    def test_rejects_invalid_pngs(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "image.png"
            for mode, size in [("RGB", (48, 48)), ("I;16", (48, 48)), ("L", (48, 47))]:
                Image.new(mode, size).save(path)
                with self.subTest(mode=mode), self.assertRaises(ValueError):
                    load_grayscale(path)
            image = Image.new("L", (48, 48))
            image.save(path, transparency=0)
            with self.assertRaisesRegex(ValueError, "transparency"):
                load_grayscale(path)
            image.save(
                path, save_all=True, append_images=[Image.new("L", (48, 48), 255)]
            )
            with self.assertRaisesRegex(ValueError, "single-frame"):
                load_grayscale(path)
            image.save(path, format="BMP")
            with self.assertRaises(UnidentifiedImageError):
                load_grayscale(path)
