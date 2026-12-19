"""Convert a grayscale PNG to a grid of panel thicknesses in millimeters."""

from math import isfinite
from pathlib import Path

from PIL import Image

SIZE = 48
MIN_THICKNESS = 0.8
MAX_THICKNESS = 3.2


def load_grayscale(path: Path) -> Image.Image:
    """Read one opaque 8-bit grayscale PNG without resizing or rescaling it."""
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
