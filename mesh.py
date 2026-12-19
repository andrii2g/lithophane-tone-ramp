"""Indexed triangle mesh for a square lithophane with a flat back."""

from dataclasses import dataclass
from math import isfinite

Point = tuple[float, float, float]
Triangle = tuple[int, int, int]
DEFAULT_WIDTH = 48.0


@dataclass
class Mesh:
    vertices: list[Point]
    triangles: list[Triangle]


def build_mesh(heights: list[list[float]], width: float = DEFAULT_WIDTH) -> Mesh:
    """Join two matching grids along their perimeter, with outward winding."""
    n = len(heights)
    if n < 2 or any(len(row) != n for row in heights):
        raise ValueError("expected a square grid of at least 2 x 2 samples")
    if not isfinite(width) or width <= 0:
        raise ValueError("width must be finite and positive")
    if any(not isfinite(h) or h <= 0 for row in heights for h in row):
        raise ValueError("each thickness must be finite and positive")

    # PNG row zero is the top. Build from the bottom left, with +Y pointing up.
    axis = [width * (i / (n - 1)) for i in range(n)]
    front = [
        (axis[x], axis[y], z)
        for y, row in enumerate(reversed(heights))
        for x, z in enumerate(row)
    ]
    back = len(front)
    vertices = front + [(x, y, 0.0) for x, y, _ in front]
    triangles: list[Triangle] = []

    def quad(a: int, b: int, c: int, d: int) -> None:
        triangles.extend([(a, b, c), (a, c, d)])

    for y in range(n - 1):
        for x in range(n - 1):
            a = y * n + x
            b, c, d = a + 1, a + n + 1, a + n
            quad(a, b, c, d)
            quad(back + a, back + d, back + c, back + b)

    def wall(a: int, b: int) -> None:
        # Follow the front boundary counterclockwise, reusing both grids' indices.
        quad(back + a, back + b, b, a)

    for i in range(n - 1):
        left = i * n
        right = left + n - 1
        top = (n - 1) * n + i
        wall(i, i + 1)
        wall(right, right + n)
        wall(top + 1, top)
        wall(left + n, left)

    return Mesh(vertices, triangles)
