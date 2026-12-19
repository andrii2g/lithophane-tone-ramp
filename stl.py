"""Binary STL export with coordinates expressed in millimeters."""

from math import hypot
from pathlib import Path
from struct import Struct

from mesh import Mesh, MeshStats, face_vector, validate_mesh

HEADER = Struct("<80sI")
POINT = Struct("<3f")
FACET = Struct("<12fH")


def write_stl(path: Path, mesh: Mesh) -> MeshStats:
    """Check and measure the exact float32 geometry a slicer will read."""
    try:
        vertices = [POINT.unpack(POINT.pack(*p)) for p in mesh.vertices]
    except OverflowError as exc:
        raise ValueError("dimensions exceed the STL float32 range") from exc
    if len({p[2] for p in vertices}) != len({p[2] for p in mesh.vertices}):
        raise ValueError("distinct thicknesses merge at STL float32 precision")
    stats = validate_mesh(Mesh(vertices, mesh.triangles))

    with path.open("wb") as stream:
        stream.write(HEADER.pack(b"Lithophane Tone Ramp (mm)", len(mesh.triangles)))
        for i, j, k in mesh.triangles:
            a, b, c = vertices[i], vertices[j], vertices[k]
            nx, ny, nz = face_vector(a, b, c)
            length = hypot(nx, ny, nz)
            normal = (nx / length, ny / length, nz / length)
            stream.write(FACET.pack(*normal, *a, *b, *c, 0))
    return stats
