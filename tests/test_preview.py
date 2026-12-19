import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

import preview
from lithophane import load_grayscale, thickness_map

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class PreviewTests(unittest.TestCase):
    def render(self, source):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "preview.png"
            heights = thickness_map(source, 0.5, 2.0)
            preview.write_preview(path, source, heights, 60, 0.5, 2.0)
            with Image.open(path) as image:
                self.assertEqual(image.format, "PNG")
                return image.copy()

    def test_ramp_colors_and_original_gray_levels(self):
        page = self.render(load_grayscale(SAMPLES / "ramp.png"))
        for i, gray in enumerate((0, 85, 170, 255)):
            x = (2 * i + 1) * preview.SIDE // 8
            y = preview.TOP + preview.SIDE // 2
            self.assertEqual(page.getpixel((preview.LEFT + x, y)), (gray,) * 3)
            self.assertEqual(
                page.getpixel((preview.RIGHT + x, y)),
                preview.thickness_color(1 - gray / 255),
            )

    def test_cross_section_uses_row_25(self):
        def profile(source):
            page = self.render(source)
            return page.crop((0, preview.PLOT_Y, page.width, page.height)).tobytes()

        source = Image.new("L", (48, 48), 255)
        thin = profile(source)
        source.paste(0, (0, 23, 48, 24))
        self.assertEqual(thin, profile(source))
        source.paste(0, (0, 24, 48, 25))
        self.assertNotEqual(thin, profile(source))
