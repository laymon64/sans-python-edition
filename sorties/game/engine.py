"""Moteur de jeu : fenêtre pygame + OpenGL, boucle principale, scenes."""

import pygame

from . import config
from .audio import AudioManager
from .gfx.renderer import Renderer
from .scenes.title import TitleScene


class Engine:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(config.WINDOW_TITLE)
        pygame.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
        pygame.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
        pygame.gl_set_attribute(
            pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
        pygame.gl_set_attribute(pygame.GL_DOUBLEBUFFER, 1)
        pygame.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
        try:
            pygame.display.set_mode(
                (config.WIDTH, config.HEIGHT), pygame.OPENGL | pygame.DOUBLEBUF)
        except pygame.error as exc:
            raise RuntimeError(
                "Impossible de créer un contexte OpenGL 3.3 core. "
                "Vérifie les pilotes graphiques de ta machine.") from exc

        self.renderer = Renderer(config.WIDTH, config.HEIGHT)
        self.audio = AudioManager()
        self.clock = pygame.time.Clock()
        self.running = True
        self.scene = None

    def set_scene(self, scene):
        if self.scene is not None:
            self.scene.exit()
        self.scene = scene
        self.scene.enter()

    def run(self):
        self.set_scene(TitleScene(self))
        while self.running:
            dt = min(self.clock.tick(config.FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.running = False
                elif self.scene is not None:
                    self.scene.handle_event(event)
            if self.scene is not None:
                self.scene.update(dt)
                self.scene.render(self.renderer)
            pygame.display.flip()
        self.shutdown()

    def shutdown(self):
        if self.scene is not None:
            self.scene.exit()
            self.scene = None
        self.audio.stop_music()
        self.renderer.delete()
        pygame.quit()
