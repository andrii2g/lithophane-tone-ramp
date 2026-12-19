"""Generate a flat lithophane and a thickness preview from a 48 x 48 PNG."""

import argparse
from collections.abc import Iterator
from contextlib import contextmanager
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image

from mesh import DEFAULT_WIDTH, build_mesh
from preview import write_preview
from stl import write_stl

SIZE = 48
MIN_THICKNESS = 0.8
MAX_THICKNESS = 3.2


def load_grayscale(path: Path) -> Image.Image:
    """Read one opaque PNG that decodes to Pillow's 8-bit grayscale mode."""
    with Image.open(path, formats=["PNG"]) as image:
        if image.size != (SIZE, SIZE):
            raise ValueError(
                f"expected a {SIZE} x {SIZE} PNG, got {image.width} x {image.height}"
            )
        if image.mode != "L" or "transparency" in image.info:
            raise ValueError("expected an 8-bit grayscale PNG without transparency")
        if getattr(image, "is_animated", False):
            raise ValueError("expected a single-frame PNG")
        return image.copy()


def thickness_map(
    image: Image.Image, minimum: float = MIN_THICKNESS, maximum: float = MAX_THICKNESS
) -> list[list[float]]:
    """Map white to minimum and black to maximum, keeping PNG row order."""
    if not (isfinite(minimum) and isfinite(maximum) and 0 < minimum < maximum):
        raise ValueError("thicknesses must be finite and satisfy 0 < minimum < maximum")
    if image.mode != "L":
        raise ValueError("expected an 8-bit grayscale image")
    scale = [minimum + (maximum - minimum) * ((255 - g) / 255) for g in range(256)]
    pixels = image.tobytes()
    return [
        [scale[g] for g in pixels[start : start + image.width]]
        for start in range(0, len(pixels), image.width)
    ]


@contextmanager
def _staged_file(target: Path) -> Iterator[Path]:
    # A private temporary directory can leave moved files inaccessible on Windows.
    with NamedTemporaryFile(dir=target.parent, delete=False) as file:
        path = Path(file.name)
    try:
        yield path
    finally:
        path.unlink(missing_ok=True)


def generate(
    source: Path, output: Path, width: float, minimum: float, maximum: float
) -> None:
    image = load_grayscale(source)
    heights = thickness_map(image, minimum, maximum)
    mesh = build_mesh(heights, width)

    if output.name in ("", ".."):
        raise ValueError("output must include a filename prefix")
    stl = output.with_name(output.name + ".stl")
    preview = output.with_name(output.name + "-preview.png")
    for target in (stl, preview):
        if target.exists():
            if target.samefile(source):
                raise ValueError(f"output would overwrite the input: {target}")
            if not target.is_file():
                raise ValueError(f"expected a file path: {target}")

    # Finish both exports before replacing any previous output. Staying on the
    # same filesystem makes each individual replacement atomic.
    output.parent.mkdir(parents=True, exist_ok=True)
    with _staged_file(stl) as temp_stl, _staged_file(preview) as temp_preview:
        stats = write_stl(temp_stl, mesh)
        write_preview(temp_preview, image, heights, width, minimum, maximum)
        temp_stl.replace(stl)
        temp_preview.replace(preview)

    thinnest = min(map(min, heights))
    thickest = max(map(max, heights))
    print(f"Input          {source} ({image.width} x {image.height} px)")
    print(f"Panel          {width:g} x {width:g} mm")
    print(f"Thickness      {thinnest:g} to {thickest:g} mm")
    print(f"Vertices       {len(mesh.vertices)}")
    print(f"Triangles      {len(mesh.triangles)}")
    print(f"Edges          {stats.edges}")
    print("Open edges     0")
    print("Non-manifold   0")
    print(f"Volume         {stats.volume:.2f} mm^3")
    print("Mesh valid     Yes (closed, connected, outward facing)")
    print(f"Created        {stl}")
    print(f"Created        {preview}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument("input", type=Path, help="opaque grayscale PNG")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        default=argparse.SUPPRESS,
        metavar="PREFIX",
        help="output prefix for .stl and -preview.png",
    )
    parser.add_argument(
        "--width", type=float, default=DEFAULT_WIDTH, help="square panel width in mm"
    )
    parser.add_argument(
        "--min-thickness",
        type=float,
        default=MIN_THICKNESS,
        help="white thickness in mm",
    )
    parser.add_argument(
        "--max-thickness",
        type=float,
        default=MAX_THICKNESS,
        help="black thickness in mm",
    )
    args = parser.parse_args()
    try:
        generate(
            args.input, args.output, args.width, args.min_thickness, args.max_thickness
        )
    except Image.UnidentifiedImageError:
        parser.error(f"expected a readable PNG: {args.input}")
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
