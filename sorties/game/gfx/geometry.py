"""Géométrie procédurale : arène, boîte, sphère, cylindre, os, âme, quad.

Aucun fichier modèle externe n'est requis : tout est construit en code.
"""

import math

import numpy as np

from ..math_utils import rotation_z, scaling, translation
from .mesh import Mesh


def _sphere_data(segments=24, rings=16):
    verts = []
    indices = []
    for ring in range(rings + 1):
        phi = math.pi * ring / rings
        y = math.cos(phi)
        r = math.sin(phi)
        for seg in range(segments + 1):
            theta = 2.0 * math.pi * seg / segments
            x = r * math.cos(theta)
            z = r * math.sin(theta)
            verts.append((x, y, z, x, y, z))
    for ring in range(rings):
        for seg in range(segments):
            a = ring * (segments + 1) + seg
            b = a + segments + 1
            indices.append((a, b, a + 1))
            indices.append((a + 1, b, b + 1))
    return np.array(verts, dtype=np.float32), indices


def _cylinder_data(segments=24, caps=True):
    verts = []
    indices = []
    for i in range(segments + 1):
        theta = 2.0 * math.pi * i / segments
        x, z = math.cos(theta), math.sin(theta)
        verts.append((x, -0.5, z, x, 0.0, z))
        verts.append((x, 0.5, z, x, 0.0, z))
    for i in range(segments):
        a = i * 2
        indices.append((a, a + 2, a + 1))
        indices.append((a + 1, a + 2, a + 3))
    if caps:
        for y, ny in ((-0.5, -1.0), (0.5, 1.0)):
            center = len(verts)
            verts.append((0.0, y, 0.0, 0.0, ny, 0.0))
            ring_start = len(verts)
            for i in range(segments + 1):
                theta = 2.0 * math.pi * i / segments
                verts.append((math.cos(theta), y, math.sin(theta), 0.0, ny, 0.0))
            for i in range(segments):
                indices.append((center, ring_start + i, ring_start + i + 1))
    return np.array(verts, dtype=np.float32), indices


def _box_data():
    faces = [
        ((0, 0, 1), [(-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)]),
        ((0, 0, -1), [(0.5, -0.5, -0.5), (-0.5, -0.5, -0.5), (-0.5, 0.5, -0.5), (0.5, 0.5, -0.5)]),
        ((1, 0, 0), [(0.5, -0.5, 0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (0.5, 0.5, 0.5)]),
        ((-1, 0, 0), [(-0.5, -0.5, -0.5), (-0.5, -0.5, 0.5), (-0.5, 0.5, 0.5), (-0.5, 0.5, -0.5)]),
        ((0, 1, 0), [(-0.5, 0.5, 0.5), (0.5, 0.5, 0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5)]),
        ((0, -1, 0), [(-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, -0.5, 0.5), (-0.5, -0.5, 0.5)]),
    ]
    verts = []
    indices = []
    for normal, corners in faces:
        base = len(verts)
        for corner in corners:
            verts.append((*corner, *normal))
        indices.append((base, base + 1, base + 2))
        indices.append((base, base + 2, base + 3))
    return np.array(verts, dtype=np.float32), indices


def _floor_data(half):
    verts = [
        (-half, 0.0, -half, 0.0, 1.0, 0.0),
        (half, 0.0, -half, 0.0, 1.0, 0.0),
        (half, 0.0, half, 0.0, 1.0, 0.0),
        (-half, 0.0, half, 0.0, 1.0, 0.0),
    ]
    return np.array(verts, dtype=np.float32), [(0, 1, 2), (0, 2, 3)]


def _quad_data():
    verts = [(-0.5, -0.5, 0.0), (0.5, -0.5, 0.0), (0.5, 0.5, 0.0), (-0.5, 0.5, 0.0)]
    return np.array(verts, dtype=np.float32), [(0, 1, 2), (0, 2, 3)]


def _soul_data(spikes=14, depth=0.22):
    """Âme : polygone épineux extrudé dans le plan XY."""
    n = spikes * 2
    ring = []
    for i in range(n):
        angle = 2.0 * math.pi * i / n
        radius = 1.0 if i % 2 == 0 else 0.58
        radius *= 1.0 + 0.10 * math.sin(i * 2.7)
        ring.append((math.cos(angle) * radius, math.sin(angle) * radius))

    verts = [
        (0.0, 0.0, depth, 0.0, 0.0, 1.0),
        (0.0, 0.0, -depth, 0.0, 0.0, -1.0),
    ]
    front_start = len(verts)
    for x, y in ring:
        verts.append((x, y, depth, 0.0, 0.0, 1.0))
    back_start = len(verts)
    for x, y in ring:
        verts.append((x, y, -depth, 0.0, 0.0, -1.0))

    indices = []
    for i in range(n):
        j = (i + 1) % n
        indices.append((0, front_start + i, front_start + j))
        indices.append((1, back_start + j, back_start + i))

    for i in range(n):
        j = (i + 1) % n
        p1, p2 = ring[i], ring[j]
        ex, ey = p2[0] - p1[0], p2[1] - p1[1]
        length = math.hypot(ey, ex) or 1.0
        nx, ny = ey / length, -ex / length
        base = len(verts)
        quad = [
            (p1[0], p1[1], depth),
            (p2[0], p2[1], depth),
            (p2[0], p2[1], -depth),
            (p1[0], p1[1], -depth),
        ]
        for vx, vy, vz in quad:
            verts.append((vx, vy, vz, nx, ny, 0.0))
        indices.append((base, base + 1, base + 2))
        indices.append((base, base + 2, base + 3))
    return np.array(verts, dtype=np.float32), indices


def _bone_data():
    """Os : cylindre le long de X avec deux lobes à chaque extrémité."""
    parts = []
    shaft_verts, shaft_indices = _cylinder_data(segments=16, caps=True)
    mat = rotation_z(math.pi / 2.0) @ scaling(0.15, 1.1, 0.15)
    parts.append((_transform(shaft_verts, mat), shaft_indices))
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            knob_verts, knob_indices = _sphere_data(segments=16, rings=12)
            mat = translation(sx * 0.62, 0.0, sz * 0.13) @ scaling(0.24)
            parts.append((_transform(knob_verts, mat), knob_indices))
    return _merge(parts)


def _transform(vertices, mat):
    vertices = np.asarray(vertices, dtype=np.float32)
    pos = vertices[:, :3]
    norm = vertices[:, 3:6]
    hom = np.concatenate([pos, np.ones((len(pos), 1), dtype=np.float32)], axis=1)
    new_pos = (hom @ mat.T)[:, :3]
    nmat = np.linalg.inv(mat[:3, :3]).T
    new_norm = norm @ nmat.T
    new_norm /= np.maximum(np.linalg.norm(new_norm, axis=1, keepdims=True), 1e-6)
    return np.concatenate([new_pos, new_norm], axis=1).astype(np.float32)


def _merge(parts):
    verts = []
    indices = []
    offset = 0
    for part_verts, part_indices in parts:
        verts.append(part_verts)
        indices.extend((np.asarray(part_indices) + offset).tolist())
        offset += len(part_verts)
    return np.concatenate(verts, axis=0), indices


def build_all(arena_half):
    """Construit tous les meshes partagés du jeu."""
    return {
        "floor": Mesh(*_floor_data(arena_half)),
        "box": Mesh(*_box_data()),
        "sphere": Mesh(*_sphere_data()),
        "cylinder": Mesh(*_cylinder_data()),
        "bone": Mesh(*_bone_data()),
        "soul": Mesh(*_soul_data()),
        "quad": Mesh(*_quad_data(), floats_per_vertex=3),
    }


def delete_all(meshes):
    for mesh in meshes.values():
        mesh.delete()
