"""Indexed triangle mesh for a square lithophane with a flat back."""

from dataclasses import dataclass
from math import fsum, hypot, isfinite

Point = tuple[float, float, float]
Triangle = tuple[int, int, int]
DEFAULT_WIDTH = 48.0


@dataclass
class Mesh:
    vertices: list[Point]
    triangles: list[Triangle]


@dataclass(frozen=True)
class MeshStats:
    edges: int
    volume: float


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


def face_vector(a: Point, b: Point, c: Point) -> Point:
    """Cross product of AB and AC. Its length is twice the triangle area."""
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx


def validate_mesh(mesh: Mesh) -> MeshStats:
    """Require one closed, outward-oriented panel with no holes or handles."""
    vertices, faces = mesh.vertices, mesh.triangles
    if not faces or any(not isfinite(v) for point in vertices for v in point):
        raise ValueError("expected a nonempty mesh with finite coordinates")
    if len(set(vertices)) != len(vertices):
        raise ValueError("duplicate vertex coordinates")

    # Each directed edge belongs to one face and must have exactly one reverse.
    owner: dict[tuple[int, int], int] = {}
    volumes = []
    for index, (a, b, c) in enumerate(faces):
        if not all(0 <= i < len(vertices) for i in (a, b, c)):
            raise ValueError(f"invalid vertex index in triangle {index}")
        x, y, z = vertices[a]
        nx, ny, nz = face_vector(vertices[a], vertices[b], vertices[c])
        area_twice = hypot(nx, ny, nz)
        if not isfinite(area_twice) or area_twice == 0:
            raise ValueError(f"degenerate triangle {index}")
        # Signed volume of the tetrahedron formed by this face and the origin.
        volumes.append((x * nx + y * ny + z * nz) / 6)
        for edge in ((a, b), (b, c), (c, a)):
            if edge in owner:
                raise ValueError(
                    f"repeated directed edge {edge} (winding or non-manifold)"
                )
            owner[edge] = index

    neighbors: list[list[int]] = [[] for _ in faces]
    for (a, b), index in owner.items():
        if (b, a) not in owner:
            raise ValueError(f"open edge {(a, b)}")
        neighbors[index].append(owner[b, a])

    # Edge counts alone also accept two independent closed panels.
    visited = set()
    pending = [0]
    while pending:
        face = pending.pop()
        if face not in visited:
            visited.add(face)
            pending.extend(neighbors[face])
    if len(visited) != len(faces):
        raise ValueError("disconnected mesh")
    edges = len(owner) // 2
    if len({a for a, _ in owner}) != len(vertices):
        raise ValueError("unused vertices")
    if len(vertices) - edges + len(faces) != 2:
        raise ValueError("expected a panel with Euler characteristic 2")
    volume = fsum(volumes)
    if not isfinite(volume) or volume <= 0:
        raise ValueError("expected positive signed volume and outward winding")
    return MeshStats(edges, volume)
