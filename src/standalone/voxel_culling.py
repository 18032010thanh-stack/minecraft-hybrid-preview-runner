"""Conservative hidden-face removal for authored opaque voxel batches.

This module has no Blender dependency. It only identifies a coincident pair of
oppositely wound quads belonging to different blocks. Materials, vertex order,
UVs, partial overlaps, gaps, alpha cutouts and ambiguous duplicates are untouched.
"""
from collections import defaultdict


def internal_opaque_faces(vertices, faces, material_indices, opaque_materials, owners):
    """Return indices of hidden quads; callers retain all other face data.

    Coordinates are compared exactly, without quantisation or tolerances. A
    tiny intentional gap therefore cannot be silently closed by this operation.
    Only the caller's positively identified opaque materials are eligible.
    """
    if len(faces) != len(material_indices) or len(faces) != len(owners):
        raise ValueError("Each face requires one material index and one block owner")
    groups = defaultdict(list)
    for index, face in enumerate(faces):
        if len(face) != 4:
            continue
        groups[tuple(sorted(tuple(vertices[vertex]) for vertex in face))].append(index)
    hidden = set()
    for candidates in groups.values():
        # More than two faces means overlapping/duplicate geometry. Leave it
        # intact rather than guessing which block owns the visible surface.
        if len(candidates) != 2:
            continue
        a, b = candidates
        if owners[a] == owners[b]:
            continue
        if material_indices[a] not in opaque_materials or material_indices[b] not in opaque_materials:
            continue
        normals = []
        for index in candidates:
            p, q, r = (vertices[vertex] for vertex in faces[index][:3])
            u = tuple(q[axis] - p[axis] for axis in range(3))
            v = tuple(r[axis] - p[axis] for axis in range(3))
            normals.append((u[1]*v[2]-u[2]*v[1],
                            u[2]*v[0]-u[0]*v[2],
                            u[0]*v[1]-u[1]*v[0]))
        if sum(x*y for x, y in zip(*normals)) < 0:
            hidden.update(candidates)
    return frozenset(hidden)
