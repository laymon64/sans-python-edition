"""Dessin partagé de l'arène 3D (sol à damier, murs, piliers lumineux)."""

from .. import config
from ..math_utils import identity, scaling, translation


def draw_arena(renderer, meshes):
    renderer.draw_mesh(
        meshes["floor"], identity(),
        config.COLOR_FLOOR_A, tile_color=config.COLOR_FLOOR_B, checker=1,
        emissive=(0.02, 0.01, 0.02), shininess=20.0,
    )

    height = config.ARENA_WALL_HEIGHT
    thickness = 0.3
    walls = [
        ((0.0, height / 2.0, -config.ARENA_HALF), (2 * config.ARENA_HALF, height, thickness)),
        ((0.0, height / 2.0, config.ARENA_HALF), (2 * config.ARENA_HALF, height, thickness)),
        ((-config.ARENA_HALF, height / 2.0, 0.0), (thickness, height, 2 * config.ARENA_HALF)),
        ((config.ARENA_HALF, height / 2.0, 0.0), (thickness, height, 2 * config.ARENA_HALF)),
    ]
    for position, size in walls:
        model = translation(*position) @ scaling(*size)
        renderer.draw_mesh(
            meshes["box"], model, config.COLOR_WALL,
            emissive=(0.03, 0.03, 0.05), shininess=30.0,
        )

    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            model = (translation(sx * config.ARENA_HALF, (height + 0.6) / 2.0,
                                 sz * config.ARENA_HALF)
                     @ scaling(0.14, height + 0.6, 0.14))
            renderer.draw_mesh(
                meshes["cylinder"], model, config.COLOR_SOUL,
                emissive=(0.35, 0.06, 0.09), shininess=60.0,
            )
