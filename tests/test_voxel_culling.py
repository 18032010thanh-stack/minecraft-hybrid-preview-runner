"""Geometry invariants for voxel interior removal; no Blender or asset download."""
from collections import Counter
import itertools
import importlib.util
from pathlib import Path
import unittest

# Load the pure helper without src.standalone.__init__, which requires bpy.
spec = importlib.util.spec_from_file_location("voxel_culling", Path(__file__).parents[1] / "src" / "standalone" / "voxel_culling.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
internal_opaque_faces = module.internal_opaque_faces


FACE_ORDER = ((0,3,2,1),(4,5,6,7),(0,1,5,4),
              (1,2,6,5),(2,3,7,6),(3,0,4,7))


def cubes(locations, materials=None, owners=None):
    vertices, faces, material_indices, block_owners = [], [], [], []
    for index, (x,y,z) in enumerate(locations):
        offset = len(vertices)
        vertices.extend((x+dx,y+dy,z+dz) for dx,dy,dz in
                        ((-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),
                         (-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)))
        faces.extend(tuple(offset+i for i in face) for face in FACE_ORDER)
        material_indices.extend([materials[index] if materials else 0]*6)
        block_owners.extend([owners[index] if owners else index]*6)
    return vertices, faces, material_indices, block_owners


def hidden_for(data, opaque=frozenset({0})):
    vertices, faces, materials, owners = data
    return internal_opaque_faces(vertices, faces, materials, opaque, owners)


def oriented_volume(vertices, faces):
    # Independent geometric invariant: the retained closed skin must enclose
    # the same physical volume. Triangulate each quad without changing winding.
    result = 0.0
    for a,b,c,d in faces:
        for i,j,k in ((a,b,c),(a,c,d)):
            p,q,r = vertices[i],vertices[j],vertices[k]
            cross = (q[1]*r[2]-q[2]*r[1],
                     q[2]*r[0]-q[0]*r[2],
                     q[0]*r[1]-q[1]*r[0])
            result += sum(x*y for x,y in zip(p,cross))/6
    return result


class VoxelCullingTests(unittest.TestCase):
    def test_isolated_cube_keeps_all_six_faces(self):
        self.assertEqual(hidden_for(cubes([(0,0,0)])), frozenset())

    def test_two_opaque_materials_remove_only_the_shared_interface(self):
        data = cubes([(0,0,0),(1,0,0)], materials=[0,1])
        vertices, faces, _, _ = data
        hidden = hidden_for(data, frozenset({0,1}))
        self.assertEqual(len(hidden), 2)
        for index in hidden:
            self.assertTrue(all(vertices[v][0] == .5 for v in faces[index]))
        kept = [face for index,face in enumerate(faces) if index not in hidden]
        self.assertEqual(len(kept), 10)
        self.assertAlmostEqual(oriented_volume(vertices, kept), 2.0)

    def test_solid_grid_retains_closed_surface_and_volume(self):
        data = cubes(list(itertools.product(range(3), repeat=3)))
        vertices, faces, _, _ = data
        hidden = hidden_for(data)
        kept = [face for index,face in enumerate(faces) if index not in hidden]
        self.assertEqual(len(faces), 162)
        self.assertEqual(len(kept), 54)
        self.assertAlmostEqual(oriented_volume(vertices, kept), 27.0)
        edges = Counter()
        for face in kept:
            points = [vertices[i] for i in face]
            for a,b in zip(points, points[1:]+points[:1]):
                edges[tuple(sorted((a,b)))] += 1
        self.assertEqual(set(edges.values()), {2})

    def test_subpixel_gap_is_never_rounded_closed(self):
        self.assertFalse(hidden_for(cubes([(0,0,0),(1+1e-9,0,0)])))

    def test_partial_overlap_is_not_an_exact_interface(self):
        self.assertFalse(hidden_for(cubes([(0,0,0),(1,.25,0)])))

    def test_alpha_or_unclassified_neighbor_keeps_interface(self):
        self.assertFalse(hidden_for(cubes([(0,0,0),(1,0,0)], materials=[0,1])))

    def test_same_winding_duplicate_blocks_are_preserved(self):
        self.assertFalse(hidden_for(cubes([(0,0,0),(0,0,0)])))

    def test_ambiguous_triple_interface_is_preserved(self):
        self.assertFalse(hidden_for(cubes([(0,0,0),(0,0,0),(1,0,0)])))

    def test_faces_of_one_owner_are_never_removed(self):
        self.assertFalse(hidden_for(cubes([(0,0,0),(1,0,0)], owners=[9,9])))

    def test_non_quad_faces_are_preserved(self):
        vertices = [(0,0,0),(1,0,0),(0,1,0)]
        self.assertFalse(internal_opaque_faces(
            vertices, [(0,1,2),(2,1,0)], [0,0], {0}, [0,1]))

    def test_mismatched_metadata_fails_before_any_mutation(self):
        data = cubes([(0,0,0)])
        vertices, faces, materials, owners = data
        with self.assertRaises(ValueError):
            internal_opaque_faces(vertices, faces, materials[:-1], {0}, owners)
        self.assertEqual(len(vertices), 8)
        self.assertEqual(len(faces), 6)


if __name__ == "__main__":
    unittest.main()
