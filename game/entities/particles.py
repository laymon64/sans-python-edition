"""Système de particules CPU, rendu en halos additifs."""

import numpy as np

from ..math_utils import clamp


class ParticleSystem:
    MAX_PARTICLES = 450

    def __init__(self):
        self.particles = []

    def spawn(self, position, velocity, color, size, life, drag=2.0, gravity=0.0):
        if len(self.particles) >= self.MAX_PARTICLES:
            return
        self.particles.append({
            "pos": np.asarray(position, dtype=np.float32).copy(),
            "vel": np.asarray(velocity, dtype=np.float32).copy(),
            "color": color,
            "size": float(size),
            "life": float(life),
            "max_life": float(life),
            "drag": float(drag),
            "gravity": float(gravity),
        })

    def burst(self, position, count, color, speed=4.0, size=0.5, life=0.6,
              gravity=0.0, rng=None):
        rng = rng or np.random
        for _ in range(count):
            direction = rng.normal(size=3).astype(np.float32)
            norm = np.linalg.norm(direction)
            if norm < 1e-6:
                direction = np.array([0.0, 1.0, 0.0], dtype=np.float32)
                norm = 1.0
            direction /= norm
            velocity = direction * speed * rng.uniform(0.35, 1.0)
            self.spawn(
                position, velocity, color,
                size * rng.uniform(0.6, 1.2),
                life * rng.uniform(0.6, 1.2),
                gravity=gravity,
            )

    def update(self, dt):
        alive = []
        for particle in self.particles:
            particle["life"] -= dt
            if particle["life"] <= 0.0:
                continue
            particle["vel"] *= max(0.0, 1.0 - particle["drag"] * dt)
            particle["vel"][1] -= particle["gravity"] * dt
            particle["pos"] += particle["vel"] * dt
            if particle["pos"][1] < 0.05:
                particle["pos"][1] = 0.05
                particle["vel"][1] = abs(particle["vel"][1]) * 0.4
            alive.append(particle)
        self.particles = alive

    def draw(self, renderer, camera):
        for particle in self.particles:
            ratio = clamp(particle["life"] / particle["max_life"], 0.0, 1.0)
            renderer.draw_glow(
                camera, particle["pos"],
                particle["size"] * (0.4 + 0.6 * ratio),
                particle["color"], intensity=ratio, alpha=ratio,
            )
