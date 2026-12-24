"""Écran titre : arène 3D animée en arrière-plan."""

import math

import pygame

from .. import config
from ..gfx import geometry
from ..gfx.camera import Camera
from ..hud import Hud
from ..math_utils import rotation_y, scaling, translation
from .battle import BattleScene
from .common import draw_arena


class TitleScene:
    def __init__(self, engine):
        self.engine = engine
        self.hud = Hud()
        self.camera = Camera()
        self.meshes = None
        self.time = 0.0

    def enter(self):
        self.meshes = geometry.build_all(config.ARENA_HALF)
        self.time = 0.0

    def exit(self):
        if self.meshes is not None:
            geometry.delete_all(self.meshes)
            self.meshes = None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self.engine.audio.play("select")
            self.engine.set_scene(BattleScene(self.engine))

    def update(self, dt):
        self.time += dt
        target = (0.0, 1.0, 0.0)
        self.camera.update(
            dt,
            (0.0, config.CAMERA_HEIGHT * 0.75, config.CAMERA_BACK * 0.9),
            target,
        )

    def render(self, renderer):
        aspect = config.WIDTH / config.HEIGHT
        renderer.set_camera(
            self.camera.view_matrix(), self.camera.proj_matrix(aspect), self.camera.eye())
        renderer.begin_scene()
        draw_arena(renderer, self.meshes)

        position = (0.0, 1.3 + math.sin(self.time * 1.8) * 0.18, 0.0)
        renderer.draw_shadow(0.0, 0.0, 2.2, alpha=0.5)
        renderer.draw_glow(self.camera, position, 4.0, config.COLOR_SOUL_GLOW,
                           intensity=0.5, alpha=0.8)
        model = (translation(*position)
                 @ rotation_y(self.time * 0.7)
                 @ scaling(config.SOUL_SIZE * 1.6))
        renderer.draw_mesh(
            self.meshes["soul"], model, config.COLOR_SOUL,
            emissive=tuple(c * 0.8 for c in config.COLOR_SOUL_GLOW), shininess=60.0,
        )

        renderer.end_scene(time=self.time)
        renderer.draw_hud(self.hud.draw_title(self.time))
