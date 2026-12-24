"""Scène de combat : phases, attaques, caméra, HUD, victoire/défaite."""

import math

import numpy as np
import pygame

from .. import config
from ..entities.bones import BoneManager
from ..entities.gaster import GasterManager
from ..entities.particles import ParticleSystem
from ..entities.soul import Soul
from ..gfx import geometry
from ..gfx.camera import Camera
from ..hud import Hud
from .common import draw_arena


class BattleScene:
    def __init__(self, engine):
        self.engine = engine
        self.hud = Hud()
        self.camera = Camera()
        self.meshes = None
        self.soul = None
        self.bones = None
        self.gaster = None
        self.particles = None
        self.dust = None

    # --- Cycle de vie ---------------------------------------------------------

    def enter(self):
        self.meshes = geometry.build_all(config.ARENA_HALF)
        self.soul = Soul()
        self.bones = BoneManager()
        self.gaster = GasterManager()
        self.particles = ParticleSystem()

        self.elapsed = 0.0
        self.phase = 1
        self.state = "fight"
        self.time = 0.0
        self.damage_flash = 0.0
        self.white_flash = 0.0
        self.fade = 1.0
        self.message = ""
        self.message_timer = 0.0

        self.music_ok = self.engine.audio.load_music()
        self.engine.audio.play_music()
        self.show_message("BATTLE START", 1.6)

        rng = np.random.default_rng(7)
        self.dust = rng.uniform(-1.0, 1.0, size=(40, 3)).astype(np.float32)
        self.dust[:, 0] *= config.ARENA_HALF * 1.4
        self.dust[:, 1] = rng.uniform(0.5, 7.0, 40)
        self.dust[:, 2] *= config.ARENA_HALF * 1.4

        self.camera.position = np.array(
            [0.0, config.CAMERA_HEIGHT, config.CAMERA_BACK + 4.0], dtype=np.float32)
        self.camera.target = np.zeros(3, dtype=np.float32)
        self.camera.trauma = 0.0

    def exit(self):
        if self.meshes is not None:
            geometry.delete_all(self.meshes)
            self.meshes = None
        self.engine.audio.stop_music()

    # --- Événements -------------------------------------------------------------

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if self.state in ("victory", "defeat") and event.key == pygame.K_RETURN:
            self.engine.audio.play("select")
            self.engine.set_scene(BattleScene(self.engine))

    def show_message(self, text, duration=1.8):
        self.message = text
        self.message_timer = duration

    def _move_input(self):
        keys = pygame.key.get_pressed()
        move_x = 0
        move_z = 0
        if any(keys[key] for key in config.KEY_LEFT):
            move_x -= 1
        if any(keys[key] for key in config.KEY_RIGHT):
            move_x += 1
        if any(keys[key] for key in config.KEY_UP):
            move_z -= 1
        if any(keys[key] for key in config.KEY_DOWN):
            move_z += 1
        return move_x, move_z

    # --- Logique ------------------------------------------------------------------

    def _handle_attack_event(self, event):
        kind = event["type"]
        audio = self.engine.audio
        if kind == "shoot":
            audio.play("shoot")
        elif kind == "bone_hit":
            audio.play("hurt")
            self.damage_flash = 1.0
            self.camera.add_trauma(0.45)
            self.particles.burst(event["position"], 18, config.COLOR_PARTICLE_HIT,
                                 speed=4.5, size=0.45, life=0.7)
        elif kind == "blaster_charge":
            audio.play("blaster_charge")
            self.show_message("GASTER BLASTERS", 1.2)
        elif kind == "blaster_fire":
            audio.play("blaster_fire")
            self.white_flash = max(self.white_flash, 0.35)
            self.camera.add_trauma(0.35)
            position = event["position"]
            self.particles.burst((position[0], 0.4, position[2]), 24,
                                 config.COLOR_PARTICLE_BLASTER, speed=6.0,
                                 size=0.55, life=0.8, gravity=4.0)
        elif kind == "blaster_hit":
            audio.play("hurt")
            self.damage_flash = 1.0
            self.camera.add_trauma(0.5)

    def _update_phase(self):
        new_phase = 1
        if self.elapsed >= config.PHASE_3_TIME:
            new_phase = 3
        elif self.elapsed >= config.PHASE_2_TIME:
            new_phase = 2
        if new_phase != self.phase:
            self.phase = new_phase
            self.engine.audio.play("phase")
            self.show_message(f"PHASE {self.phase}", 1.6)
            self.white_flash = 0.5
            self.camera.add_trauma(0.25)
            self.particles.burst((0.0, 1.0, 0.0), 40, config.COLOR_SOUL_GLOW,
                                 speed=7.0, size=0.5, life=1.0)

    def _end_battle(self, state):
        self.state = state
        self.engine.audio.stop_music()
        if state == "victory":
            self.engine.audio.play("victory")
            self.white_flash = 1.0
            self.message_timer = 0.0
        else:
            self.engine.audio.play("defeat")
            self.particles.burst(self.soul.position, 60, config.COLOR_SOUL_GLOW,
                                 speed=6.0, size=0.6, life=1.2)
            self.camera.add_trauma(0.8)

    def update(self, dt):
        self.time += dt
        self.fade = max(0.0, self.fade - dt * 1.5)
        self.damage_flash = max(0.0, self.damage_flash - dt * 2.2)
        self.white_flash = max(0.0, self.white_flash - dt * 3.0)
        self.message_timer = max(0.0, self.message_timer - dt)
        self.particles.update(dt)

        if self.state == "fight":
            self.elapsed += dt
            self._update_phase()
            move_x, move_z = self._move_input()
            self.soul.update(dt, move_x, move_z)
            for event in self.bones.update(dt, self.soul, self.phase):
                self._handle_attack_event(event)
            for event in self.gaster.update(dt, self.soul, self.phase):
                self._handle_attack_event(event)
            if not self.soul.alive:
                self._end_battle("defeat")
            elif self.elapsed >= config.BATTLE_DURATION:
                self._end_battle("victory")
        else:
            self.soul.update(dt, 0.0, 0.0)

        target = np.array(
            [self.soul.position[0] * 0.25, 0.0, self.soul.position[2] * 0.25],
            dtype=np.float32)
        desired = target + np.array(
            [0.0, config.CAMERA_HEIGHT, config.CAMERA_BACK], dtype=np.float32)
        self.camera.update(dt, desired, target)

    # --- Rendu ----------------------------------------------------------------------

    def render(self, renderer):
        aspect = config.WIDTH / config.HEIGHT
        renderer.set_camera(
            self.camera.view_matrix(), self.camera.proj_matrix(aspect), self.camera.eye())
        renderer.begin_scene()
        draw_arena(renderer, self.meshes)

        for index, point in enumerate(self.dust):
            alpha = 0.10 + 0.05 * math.sin(self.time * 1.5 + index)
            renderer.draw_glow(self.camera, point, 0.12, (0.6, 0.65, 1.0),
                               intensity=0.4, alpha=alpha)

        self.bones.draw(renderer, self.meshes, self.camera)
        if self.soul.alive or self.state == "victory":
            self.soul.draw(renderer, self.meshes, self.camera, self.time)
        self.gaster.draw(renderer, self.meshes, self.camera)
        self.particles.draw(renderer, self.camera)

        renderer.end_scene(
            time=self.time,
            damage=self.damage_flash,
            flash=self.white_flash,
            fade=self.fade,
            tint=config.PHASE_TINTS[self.phase],
        )
        renderer.draw_hud(self.hud.draw_battle(self))
