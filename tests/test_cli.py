import struct
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RAMP = ROOT / "samples" / "ramp.png"


class CliTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, ROOT / "lithophane.py", *args],
            cwd=self.cwd,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def assert_cli_error(self, *args):
        result = self.run_cli(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(result.stderr.strip())
        self.assertNotIn("Traceback", result.stderr)

    def test_default_panel_reports_counts_and_preserves_dotted_prefix(self):
        result = self.run_cli(RAMP, "--output", "nested/folder/ramp.v1")
        self.assertEqual(result.returncode, 0, result.stderr)
        for count in ("4608", "9212", "13818"):
            self.assertIn(count, result.stdout)
        folder = self.cwd / "nested" / "folder"
        self.assertTrue((folder / "ramp.v1.stl").is_file())
        self.assertTrue((folder / "ramp.v1-preview.png").is_file())

    def test_custom_dimensions_reach_the_exported_files(self):
        result = self.run_cli(
            RAMP,
            "--output",
            "panel",
            "--width",
            "60",
            "--min-thickness",
            "0.6",
            "--max-thickness",
            "3.0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = (self.cwd / "panel.stl").read_bytes()
        points = {
            face[i : i + 3]
            for face in struct.iter_unpack("<12fH", data[84:])
            for i in (3, 6, 9)
        }
        xs, ys, zs = zip(*points)
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (0, 60, 0, 60))
        self.assertEqual((min(zs), max(zs)), (0, 3))
        self.assertAlmostEqual(min(z for z in zs if z > 0), 0.6)
        with Image.open(self.cwd / "panel-preview.png") as preview:
            self.assertEqual(preview.format, "PNG")
            preview.load()

    def test_bad_arguments_and_input_leave_no_outputs(self):
        self.assert_cli_error(RAMP)
        self.assert_cli_error(RAMP, "--output", "panel", "--width", "nan")
        self.assert_cli_error(RAMP, "--output", "panel", "--min-thickness", "4")
        self.assert_cli_error("missing.png", "--output", "panel")
        self.assertEqual(list(self.cwd.iterdir()), [])

    def test_preview_cannot_overwrite_input(self):
        source = self.cwd / "panel-preview.png"
        source.write_bytes(RAMP.read_bytes())
        self.assert_cli_error(source, "--output", "panel")
        self.assertEqual(source.read_bytes(), RAMP.read_bytes())
        self.assertFalse((self.cwd / "panel.stl").exists())

    def test_stl_precision_error_preserves_both_previous_outputs(self):
        stl = self.cwd / "panel.stl"
        preview = self.cwd / "panel-preview.png"
        stl.write_bytes(b"previous model")
        preview.write_bytes(b"previous preview")
        self.assert_cli_error(
            RAMP, "-o", "panel", "--min-thickness", "1", "--max-thickness", "1.00000001"
        )
        self.assertEqual(stl.read_bytes(), b"previous model")
        self.assertEqual(preview.read_bytes(), b"previous preview")
        self.assertEqual(set(self.cwd.iterdir()), {stl, preview})
