"""Configuration centrale du jeu Sans Battle 3D.

Tous les paramètres de tuning (fenêtre, arène, âme, phases, attaques)
se règlent ici.
"""

import os

import pygame

# Racine du projet (dossier parent de game/).
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Chemin de la musique : à placer à côté de run_game.py.
MUSIC_PATH = os.path.join(BASE_DIR, "MEGALOVANIA.mp3")

WINDOW_TITLE = "Sans Battle 3D"
WIDTH = 1280
HEIGHT = 720
FPS = 60

# --- Arène -----------------------------------------------------------------
ARENA_HALF = 10.0          # L'arène s'étend de -ARENA_HALF à +ARENA_HALF en X et Z.
ARENA_WALL_HEIGHT = 2.4
ARENA_FLOOR_Y = 0.0

# --- Âme (joueur) ----------------------------------------------------------
SOUL_MAX_HP = 92
SOUL_SPEED = 7.2           # Unités par seconde.
SOUL_SIZE = 0.62           # Taille du modèle 3D.
SOUL_RADIUS = 0.42         # Rayon de collision.
SOUL_HOVER_Y = 0.85        # Hauteur de lévitation au-dessus du sol.
SOUL_INVULN_TIME = 0.9     # Invulnérabilité après un dégât.

# --- Déroulé du combat -----------------------------------------------------
BATTLE_DURATION = 60.0     # Victoire après 60 secondes.
PHASE_2_TIME = 20.0        # Phase 2 après 20 secondes.
PHASE_3_TIME = 40.0        # Phase 3 après 40 secondes.

# --- Attaques --------------------------------------------------------------
BONE_DAMAGE = 7
BONE_RADIUS = 0.38
BLASTER_DAMAGE = 12
BLASTER_RADIUS = 1.15
BLASTER_TELEGRAPH_TIME = 0.9
BLASTER_ACTIVE_TIME = 0.35
BLASTER_FADE_TIME = 0.45

# --- Caméra ----------------------------------------------------------------
CAMERA_FOV = 46.0
CAMERA_HEIGHT = 15.5
CAMERA_BACK = 10.5
CAMERA_NEAR = 0.1
CAMERA_FAR = 120.0

# --- Couleurs (RGB 0..1 pour OpenGL) ---------------------------------------
COLOR_BG = (0.016, 0.016, 0.031)
COLOR_FLOOR_A = (0.09, 0.09, 0.13)
COLOR_FLOOR_B = (0.16, 0.05, 0.09)
COLOR_WALL = (0.12, 0.12, 0.18)
COLOR_SOUL = (0.85, 0.05, 0.12)
COLOR_SOUL_GLOW = (1.0, 0.15, 0.2)
COLOR_BONE = (0.92, 0.92, 0.85)
COLOR_BONE_GLOW = (0.55, 0.65, 1.0)
COLOR_BLASTER = (1.0, 0.85, 0.4)
COLOR_BLASTER_CORE = (1.0, 0.98, 0.85)
COLOR_PARTICLE_HIT = (1.0, 0.3, 0.35)
COLOR_PARTICLE_BONE = (0.8, 0.85, 1.0)
COLOR_PARTICLE_BLASTER = (1.0, 0.8, 0.35)

# Teintes de post-processing par phase.
PHASE_TINTS = {
    1: (1.0, 1.0, 1.0),
    2: (1.0, 0.92, 0.95),
    3: (1.0, 0.82, 0.82),
}

# --- Contrôles -------------------------------------------------------------
# ZQSD (azerty) et WASD (qwerty) ainsi que les flèches.
KEY_UP = (pygame.K_z, pygame.K_w, pygame.K_UP)
KEY_DOWN = (pygame.K_s, pygame.K_DOWN)
KEY_LEFT = (pygame.K_q, pygame.K_a, pygame.K_LEFT)
KEY_RIGHT = (pygame.K_d, pygame.K_RIGHT)
