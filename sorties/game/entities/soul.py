"""L'âme du joueur : déplacement, collisions, drawable 3D."""

import math

import numpy as np

from .. import config
from ..math_utils import clamp, rotation_x, rotation_y, rotation_z, scaling, translation


class Soul:
    def __init__(self):
        self.position = np.array(
            [0.0, config.SOUL_HOVER_Y, config.ARENA_HALF * 0.55], dtype=np.float32)
        self.velocity = np.zeros(3, dtype=np.float32)
        self.max_hp = config.SOUL_MAX_HP
        self.hp = self.max_hp
        self.invuln = 0.0
        self.hurt_flash = 0.0
        self.tilt_z = 0.0
        self.tilt_x = 0.0
        self.bob_time = 0.0
        self.alive = True

    def update(self, dt, move_x, move_z):
        self.bob_time += dt
        direction = np.array([move_x, 0.0, move_z], dtype=np.float32)
        norm = np.linalg.norm(direction)
        if norm > 1.0:
            direction /= norm
        target_velocity = direction * config.SOUL_SPEED
        factor = 1.0 - math.exp(-14.0 * dt)
        self.velocity += (target_velocity - self.velocity) * factor
        self.position += self.velocity * dt

        limit = config.ARENA_HALF - 0.6
        self.position[0] = clamp(self.position[0], -limit, limit)
        self.position[2] = clamp(self.position[2], -limit, limit)
        self.position[1] = config.SOUL_HOVER_Y + math.sin(self.bob_time * 3.2) * 0.12

        factor_tilt = 1.0 - math.exp(-8.0 * dt)
        self.tilt_z += (-self.velocity[0] * 0.055 - self.tilt_z) * factor_tilt
        self.tilt_x += (self.velocity[2] * 0.055 - self.tilt_x) * factor_tilt

        self.invuln = max(0.0, self.invuln - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt * 2.5)

    def take_damage(self, amount):
        if self.invuln > 0.0 or not self.alive:
            return False
        self.hp = max(0, self.hp - amount)
        self.invuln = config.SOUL_INVULN_TIME
        self.hurt_flash = 1.0
        if self.hp <= 0:
            self.alive = False
        return True

    def model_matrix(self, camera):
        yaw = camera.yaw_towards(self.position)
        squash = 1.0 + self.hurt_flash * 0.25
        return (
            translation(*self.position)
            @ rotation_y(yaw)
            @ rotation_z(self.tilt_z)
            @ rotation_x(self.tilt_x)
            @ scaling(config.SOUL_SIZE * squash, config.SOUL_SIZE / squash, config.SOUL_SIZE)
        )

    def draw(self, renderer, meshes, camera, time):
        renderer.draw_shadow(self.position[0], self.position[2], 1.7, alpha=0.5)
        pulse = 0.85 + 0.15 * math.sin(time * 4.0)
        blink = 1.0
        if self.invuln > 0.0 and int(self.invuln * 12) % 2 == 0:
            blink = 0.25
        renderer.draw_glow(
            camera, self.position, 2.7 * pulse, config.COLOR_SOUL_GLOW,
            intensity=0.55 * pulse * blink, alpha=0.8,
        )
        flash = self.hurt_flash * 0.8
        color = tuple(
            (config.COLOR_SOUL[i] * (1.0 - flash) + flash) * blink for i in range(3))
        emissive = tuple(
            config.COLOR_SOUL_GLOW[i] * (0.5 + 0.5 * pulse) * blink for i in range(3))
        renderer.draw_mesh(
            meshes["soul"], self.model_matrix(camera), color,
            emissive=emissive, shininess=60.0,
        )
