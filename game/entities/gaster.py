"""Gaster Blasters : zones telegraphed au sol puis piliers de lumière."""

import numpy as np

from .. import config
from ..math_utils import clamp, scaling, translation


class GasterBlaster:
    def __init__(self, x, z):
        self.position = np.array([x, 0.0, z], dtype=np.float32)
        self.state = "telegraph"
        self.timer = config.BLASTER_TELEGRAPH_TIME

    @property
    def done(self):
        return self.state == "done"

    def update(self, dt, soul):
        events = []
        self.timer -= dt
        if self.state == "telegraph" and self.timer <= 0.0:
            self.state = "active"
            self.timer = config.BLASTER_ACTIVE_TIME
            events.append({"type": "blaster_fire", "position": self.position.copy()})
            target = np.array(
                [self.position[0], soul.position[1], self.position[2]], dtype=np.float32)
            distance = np.linalg.norm(soul.position - target)
            if distance < config.BLASTER_RADIUS + config.SOUL_RADIUS * 0.5:
                if soul.take_damage(config.BLASTER_DAMAGE):
                    events.append({"type": "blaster_hit", "position": soul.position.copy()})
        elif self.state == "active" and self.timer <= 0.0:
            self.state = "fade"
            self.timer = config.BLASTER_FADE_TIME
        elif self.state == "fade" and self.timer <= 0.0:
            self.state = "done"
        return events

    def draw(self, renderer, meshes, camera):
        x, z = float(self.position[0]), float(self.position[2])
        if self.state == "telegraph":
            progress = 1.0 - self.timer / config.BLASTER_TELEGRAPH_TIME
            radius = config.BLASTER_RADIUS * (1.7 - 0.7 * progress)
            renderer.draw_floor_glow(
                (x, 0.03, z), radius * 2.6, config.COLOR_BLASTER,
                intensity=0.5 + progress, alpha=0.35 + 0.5 * progress,
            )
            renderer.draw_floor_glow(
                (x, 0.035, z), config.BLASTER_RADIUS * 2.0, (0.0, 0.0, 0.0),
                alpha=0.35, blend="alpha",
            )
            height = max(0.05, 6.0 * progress)
            model = (translation(x, height / 2.0, z)
                     @ scaling(config.BLASTER_RADIUS * 0.16, height,
                               config.BLASTER_RADIUS * 0.16))
            renderer.draw_mesh(
                meshes["cylinder"], model, config.COLOR_BLASTER,
                emissive=config.COLOR_BLASTER, shininess=90.0,
            )
        elif self.state == "active":
            height = 9.0
            model = (translation(x, height / 2.0, z)
                     @ scaling(config.BLASTER_RADIUS * 0.85, height,
                               config.BLASTER_RADIUS * 0.85))
            renderer.draw_mesh(
                meshes["cylinder"], model, config.COLOR_BLASTER_CORE,
                emissive=config.COLOR_BLASTER, shininess=90.0,
            )
            renderer.draw_glow(camera, (x, 1.4, z), config.BLASTER_RADIUS * 4.5,
                               config.COLOR_BLASTER, intensity=0.85, alpha=0.9)
            renderer.draw_floor_glow(
                (x, 0.04, z), config.BLASTER_RADIUS * 3.4, config.COLOR_BLASTER_CORE,
                intensity=1.2, alpha=0.9,
            )
        else:
            ratio = clamp(self.timer / config.BLASTER_FADE_TIME, 0.0, 1.0)
            if ratio <= 0.02:
                return
            height = max(9.0 * ratio, 0.02)
            radial = max(config.BLASTER_RADIUS * 0.85 * ratio, 0.02)
            model = (translation(x, height / 2.0, z) @ scaling(radial, height, radial))
            emissive = tuple(c * ratio for c in config.COLOR_BLASTER)
            renderer.draw_mesh(
                meshes["cylinder"], model, config.COLOR_BLASTER_CORE,
                emissive=emissive, shininess=90.0,
            )


class GasterManager:
    def __init__(self):
        self.blasters = []
        self.timer = 4.0
        self.rng = np.random.default_rng()

    def reset(self):
        self.blasters = []
        self.timer = 4.0

    def update(self, dt, soul, phase):
        events = []
        limit = config.ARENA_HALF - 1.0
        if phase >= 3 and soul.alive:
            self.timer -= dt
            if self.timer <= 0.0:
                count = 3
                base_x = float(np.clip(soul.position[0], -limit, limit))
                base_z = float(np.clip(soul.position[2], -limit, limit))
                for _ in range(count):
                    x = float(np.clip(base_x + self.rng.uniform(-1.6, 1.6), -limit, limit))
                    z = float(np.clip(base_z + self.rng.uniform(-1.6, 1.6), -limit, limit))
                    self.blasters.append(GasterBlaster(x, z))
                events.append({"type": "blaster_charge"})
                self.timer = 6.5

        for blaster in self.blasters:
            events.extend(blaster.update(dt, soul))
        self.blasters = [blaster for blaster in self.blasters if not blaster.done]
        return events

    def draw(self, renderer, meshes, camera):
        for blaster in self.blasters:
            blaster.draw(renderer, meshes, camera)
