# Lithophane Tone Ramp

Turn a **48 × 48 grayscale PNG** into a flat, closed panel for 3D printing.
Dark pixels make the panel thicker. Light pixels make it thinner, so more
light passes through when you hold it in front of a lamp.

![A grayscale sailboat, its thickness map in millimeters and a cross-section through the sails](docs/silhouette-preview.png)

## Generate a panel

Use Python 3.10 or later. Pillow is the only dependency. From the repository
root, create an environment and run the stepped sample.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe lithophane.py samples/ramp.png --output output/ramp
```

**macOS or Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python lithophane.py samples/ramp.png --output output/ramp
```

Open [the ramp preview](docs/ramp-preview.png) to see the expected result.
The command creates two files.

- `output/ramp.stl` is a binary STL. Import it in millimeters and check
  that the panel measures 48 × 48 mm in your slicer.
- `output/ramp-preview.png` shows the input, the thickness of each sample
  and a profile across row 25. The arrows mark that row on both images.

The preview describes the geometry. Actual brightness depends on the material,
print settings and backlight. Try the ramp first to choose a thickness range.

## Use your own image

Supply a single opaque 48 × 48 PNG that Pillow reads as grayscale mode `L`.
The generator preserves the pixel values and rejects color, transparency,
animation and other image sizes. With the environment active, try a larger panel.

```sh
python lithophane.py samples/silhouette.png -o output/boat --width 60 --min-thickness 0.6 --max-thickness 3.0
```

| Argument | Default | Meaning |
| --- | --- | --- |
| `-o`, `--output` | Required | Filename prefix for both outputs, including any directory |
| `--width` | 48 mm | Width and height of the square panel |
| `--min-thickness` | 0.8 mm | Total thickness at white |
| `--max-thickness` | 3.2 mm | Total thickness at black |

Use finite positive dimensions with the minimum below the maximum. The CLI
creates missing output directories and replaces existing files with the same
prefix after both exports have been generated. It refuses to overwrite the input.

## From pixels to a solid

For each gray level from 0 to 255, the generator computes the front height
above a flat back at `z = 0`.

```text
thickness = minimum + (maximum - minimum) × (255 - gray) / 255
```

The [ramp](samples/ramp.png) has four bands, each 12 pixels wide.

| Gray level | 0 (black) | 85 | 170 | 255 (white) |
| --- | ---: | ---: | ---: | ---: |
| Default thickness | 3.2 mm | 2.4 mm | 1.6 mm | 0.8 mm |

Each pixel becomes one vertex on the front. The outer samples sit on the
panel edges, so there are 47 intervals across the width. Adjacent samples
form slopes between the flat bands. The first image row is at the top
when viewed from the raised side.

The front and back each contain 47 × 47 squares split into two triangles.
The side walls reuse the perimeter vertices, adding 376 triangles. The
result has **4,608 vertices, 9,212 triangles and 13,818 distinct edges**.

Before export, the generator checks the actual 32-bit STL coordinates.
Every edge must occur exactly twice in opposite directions. The triangles
must have nonzero area and form a single connected shell with positive
signed volume and Euler characteristic 2.

## Tests and fixtures

Run the tests with the environment active. No printer is required.

```sh
python -m unittest discover -s tests -v
```

The tests include a binary STL read-back, checks on deliberately broken meshes
and end-to-end CLI runs. The [gradient](samples/gradient.png) checks smooth
progression, the [checkerboard](samples/checkerboard.png) stresses adjacent
height changes, and the [sailboat](samples/silhouette.png) makes orientation
easy to check. Run `python samples/generate.py` to rebuild all four inputs.

## Background

- [Koone et al., *Data for all* (Science Advances, 2022)](https://monaminkara.com/static/publications/Data_for_all.pdf)
- [Library of Congress guide to binary STL](https://www.loc.gov/preservation/digital/formats/fdd/fdd000505.shtml)
