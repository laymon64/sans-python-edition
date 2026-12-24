"""Caméra orbitale avec suivi fluide et secousses."""

import math

import numpy as np

from .. import config
from ..math_utils import billboard_model, look_at, perspective


class Camera:
    def __init__(self):
        self.position = np.array(
            [0.0, config.CAMERA_HEIGHT, config.CAMERA_BACK], dtype=np.float32)
        self.target = np.zeros(3, dtype=np.float32)
        self.trauma = 0.0
        self._shake = np.zeros(3, dtype=np.float32)

    def add_trauma(self, amount):
        self.trauma = min(1.0, self.trauma + amount)

    def update(self, dt, desired_position, desired_target):
        factor = 1.0 - math.exp(-5.0 * dt)
        self.position += (np.asarray(desired_position, dtype=np.float32) - self.position) * factor
        self.target += (np.asarray(desired_target, dtype=np.float32) - self.target) * factor
        self.trauma = max(0.0, self.trauma - dt * 1.6)
        strength = self.trauma ** 2 * 0.55
        self._shake = np.random.uniform(-strength, strength, 3).astype(np.float32)

    def eye(self):
        return self.position + self._shake

    def forward(self):
        direction = self.target - self.eye()
        norm = np.linalg.norm(direction)
        if norm < 1e-6:
            return np.array([0.0, -1.0, 0.0], dtype=np.float32)
        return direction / norm

    def view_matrix(self):
        return look_at(self.eye(), self.target, (0.0, 1.0, 0.0))

    def proj_matrix(self, aspect):
        return perspective(config.CAMERA_FOV, aspect, config.CAMERA_NEAR, config.CAMERA_FAR)

    def billboard(self, center, size):
        forward = self.forward()
        right = np.cross(forward, np.array([0.0, 1.0, 0.0], dtype=np.float32))
        norm = np.linalg.norm(right)
        if norm < 1e-6:
            right = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        else:
            right /= norm
        up = np.cross(right, forward)
        return billboard_model(
            np.asarray(center, dtype=np.float32), right, up, forward, size)

    def yaw_towards(self, point):
        """Angle Y pour orienter la face +Z d'un modèle vers la caméra."""
        eye = self.eye()
        return math.atan2(eye[0] - point[0], eye[2] - point[2])
