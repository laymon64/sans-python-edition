"""Utilitaires mathématiques : scalaires et matrices numpy.

Convention : matrices standard (vecteur colonne, translation dans la
dernière colonne). Elles sont composées avec ``@`` dans l'ordre normal
(``T @ R @ S``) et transposées au moment de l'envoi à OpenGL.
"""

import math

import numpy as np


def clamp(value, low, high):
    return max(low, min(high, value))


def lerp(a, b, t):
    return a + (b - a) * t


def damp(a, b, smoothing, dt):
    """Interpolation exponentielle indépendante du frame rate."""
    return lerp(a, b, 1.0 - math.exp(-smoothing * dt))


def ease_out_cubic(t):
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(t):
    t = clamp(t, 0.0, 1.0)
    return t ** 3


def ease_out_back(t):
    t = clamp(t, 0.0, 1.0)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def smoothstep(edge0, edge1, x):
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# --- Matrices ---------------------------------------------------------------

def identity():
    return np.eye(4, dtype=np.float32)


def translation(x, y, z):
    mat = np.eye(4, dtype=np.float32)
    mat[0, 3] = x
    mat[1, 3] = y
    mat[2, 3] = z
    return mat


def scaling(x, y=None, z=None):
    if y is None:
        y = x
    if z is None:
        z = x
    mat = np.eye(4, dtype=np.float32)
    mat[0, 0] = x
    mat[1, 1] = y
    mat[2, 2] = z
    return mat


def rotation_x(angle):
    c, s = math.cos(angle), math.sin(angle)
    mat = np.eye(4, dtype=np.float32)
    mat[1, 1] = c
    mat[1, 2] = -s
    mat[2, 1] = s
    mat[2, 2] = c
    return mat


def rotation_y(angle):
    c, s = math.cos(angle), math.sin(angle)
    mat = np.eye(4, dtype=np.float32)
    mat[0, 0] = c
    mat[0, 2] = s
    mat[2, 0] = -s
    mat[2, 2] = c
    return mat


def rotation_z(angle):
    c, s = math.cos(angle), math.sin(angle)
    mat = np.eye(4, dtype=np.float32)
    mat[0, 0] = c
    mat[0, 1] = -s
    mat[1, 0] = s
    mat[1, 1] = c
    return mat


def perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    mat = np.zeros((4, 4), dtype=np.float32)
    mat[0, 0] = f / aspect
    mat[1, 1] = f
    mat[2, 2] = (far + near) / (near - far)
    mat[2, 3] = (2.0 * far * near) / (near - far)
    mat[3, 2] = -1.0
    return mat


def ortho(left, right, bottom, top, near, far):
    mat = np.zeros((4, 4), dtype=np.float32)
    mat[0, 0] = 2.0 / (right - left)
    mat[1, 1] = 2.0 / (top - bottom)
    mat[2, 2] = -2.0 / (far - near)
    mat[3, 0] = -(right + left) / (right - left)
    mat[3, 1] = -(top + bottom) / (top - bottom)
    mat[3, 2] = -(far + near) / (far - near)
    mat[3, 3] = 1.0
    return mat


def look_at(eye, center, up):
    eye = np.asarray(eye, dtype=np.float32)
    center = np.asarray(center, dtype=np.float32)
    up = np.asarray(up, dtype=np.float32)
    forward = center - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    true_up = np.cross(right, forward)
    mat = np.eye(4, dtype=np.float32)
    mat[0, :3] = right
    mat[1, :3] = true_up
    mat[2, :3] = -forward
    mat[0, 3] = -np.dot(right, eye)
    mat[1, 3] = -np.dot(true_up, eye)
    mat[2, 3] = np.dot(forward, eye)
    return mat


def normal_matrix(model):
    """Matrice des normales : transposée de l'inverse du bloc 3x3."""
    return np.linalg.inv(model[:3, :3]).T.astype(np.float32)


def billboard_model(center, right, up, forward, size):
    """Matrice qui oriente une quad XY face à la caméra."""
    mat = np.eye(4, dtype=np.float32)
    mat[:3, 0] = right * size
    mat[:3, 1] = up * size
    mat[:3, 2] = forward * size
    mat[:3, 3] = center
    return mat
