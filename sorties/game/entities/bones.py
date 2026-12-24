"""Attaques d'os : projectiles 3D et patterns par phase."""

import math

import numpy as np

from .. import config
from ..math_utils import rotation_y, rotation_z, translation


class Bone:
    def __init__(self, position, velocity):
        self.position = np.asarray(position, dtype=np.float32)
        self.velocity = np.asarray(velocity, dtype=np.float32)
        self.heading = math.atan2(-self.velocity[2], self.velocity[0])
        self.angle = 0.0
        self.spin_speed = float(np.random.uniform(6.0, 10.0)) * float(
            np.random.choice([-1.0, 1.0]))
        self.alive = True
        self.radius = config.BONE_RADIUS

    def rotation_matrix(self):
        return rotation_y(self.heading) @ rotation_z(self.angle)

    def model_matrix(self):
        return translation(*self.position) @ self.rotation_matrix()

    def update(self, dt):
        self.position += self.velocity * dt
        self.angle += self.spin_speed * dt
        limit = config.ARENA_HALF + 4.0
        if abs(self.position[0]) > limit or abs(self.position[2]) > limit:
            self.alive = False

    def collision_points(self):
        axis = self.rotation_matrix()[:3, :3] @ np.array([1.0, 0.0, 0.0])
        return [self.position + axis * offset for offset in (-0.55, 0.0, 0.55)]

    def hits(self, soul):
        for point in self.collision_points():
            distance = np.linalg.norm(point - soul.position)
            if distance < self.radius + config.SOUL_RADIUS:
                return True
        return False

    def draw(self, renderer, meshes, camera):
        renderer.draw_shadow(self.position[0], self.position[2], 1.5, alpha=0.35)
        renderer.draw_glow(camera, self.position, 1.6, config.COLOR_BONE_GLOW,
                           intensity=0.16, alpha=0.5)
        renderer.draw_mesh(
            meshes["bone"], self.model_matrix(), config.COLOR_BONE,
            emissive=(0.10, 0.10, 0.15), shininess=80.0,
        )


class BoneManager:
    """Spawns et collisions des os, difficulté progressive par phase."""

    def __init__(self):
        self.bones = []
        self.spawn_timer = 1.2
        self.sweep_timer = 3.0
        self.rng = np.random.default_rng()

    def reset(self):
        self.bones = []
        self.spawn_timer = 1.2
        self.sweep_timer = 3.0

    def _spawn_aimed(self, soul, speed, count=1, spread=0.0):
        angle = self.rng.uniform(0.0, 2.0 * math.pi)
        distance = config.ARENA_HALF + 3.0
        spawn = np.array([
            soul.position[0] + math.cos(angle) * distance,
            config.SOUL_HOVER_Y + self.rng.uniform(-0.15, 0.25),
            soul.position[2] + math.sin(angle) * distance,
        ], dtype=np.float32)
        lead = soul.position + soul.velocity * 0.25
        direction = lead - spawn
        direction[1] = 0.0
        direction /= max(1e-6, np.linalg.norm(direction))
        base_angle = math.atan2(direction[2], direction[0])
        offsets = np.linspace(-spread, spread, count) if count > 1 else [0.0]
        for offset in offsets:
            a = base_angle + offset
            velocity = np.array(
                [math.cos(a) * speed, 0.0, math.sin(a) * speed], dtype=np.float32)
            self.bones.append(Bone(spawn, velocity))

    def _spawn_sweep(self, phase):
        side = float(self.rng.choice([-1.0, 1.0]))
        speed = 7.0 + phase * 1.5
        position = (
            side * (config.ARENA_HALF + 1.5),
            config.SOUL_HOVER_Y + self.rng.uniform(-0.2, 0.4),
            self.rng.uniform(-config.ARENA_HALF * 0.8, config.ARENA_HALF * 0.8),
        )
        velocity = (-side * speed, 0.0, self.rng.uniform(-1.5, 1.5))
        self.bones.append(Bone(position, velocity))

    def update(self, dt, soul, phase):
        events = []
        self.spawn_timer -= dt
        self.sweep_timer -= dt

        if self.spawn_timer <= 0.0 and soul.alive:
            if phase == 1:
                self._spawn_aimed(soul, speed=6.5)
                self.spawn_timer = 1.35
            elif phase == 2:
                if self.rng.random() < 0.35:
                    self._spawn_aimed(soul, speed=8.0, count=3, spread=0.22)
                else:
                    self._spawn_aimed(soul, speed=8.0)
                self.spawn_timer = 1.0
            else:
                roll = self.rng.random()
                if roll < 0.4:
                    self._spawn_aimed(soul, speed=9.5, count=5, spread=0.30)
                elif roll < 0.7:
                    self._spawn_aimed(soul, speed=10.0, count=2, spread=0.12)
                else:
                    self._spawn_aimed(soul, speed=9.0)
                self.spawn_timer = 0.75
            events.append({"type": "shoot"})

        if self.sweep_timer <= 0.0 and soul.alive and phase >= 2:
            self._spawn_sweep(phase)
            self.sweep_timer = 2.6 if phase == 2 else 1.8
            events.append({"type": "shoot"})

        for bone in self.bones:
            bone.update(dt)
            if bone.alive and bone.hits(soul):
                if soul.take_damage(config.BONE_DAMAGE):
                    events.append({"type": "bone_hit", "position": soul.position.copy()})
                bone.alive = False
        self.bones = [bone for bone in self.bones if bone.alive]
        return events

    def draw(self, renderer, meshes, camera):
        for bone in self.bones:
            bone.draw(renderer, meshes, camera)
