"""HUD 2D pygame dessiné par-dessus le rendu OpenGL."""

import math

import pygame

from . import config


def _load_font(size):
    for name in ("monospace", "dejavusansmono", "liberationmono"):
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


class Hud:
    def __init__(self):
        self.font_big = _load_font(64)
        self.font_medium = _load_font(32)
        self.font_small = _load_font(22)

    def _text(self, surface, font, text, position, color, center=False):
        image = font.render(text, True, color)
        rect = image.get_rect()
        if center:
            rect.center = position
        else:
            rect.topleft = position
        surface.blit(image, rect)

    def _bar(self, surface, rect, ratio, color, back=(40, 40, 50)):
        pygame.draw.rect(surface, back, rect)
        ratio = max(0.0, min(1.0, ratio))
        fill = rect.copy()
        fill.width = int(rect.width * ratio)
        if fill.width > 0:
            pygame.draw.rect(surface, color, fill)
        pygame.draw.rect(surface, (220, 220, 230), rect, 2)

    def draw_battle(self, battle):
        surface = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        soul = battle.soul

        self._text(surface, self.font_medium, f"HP {soul.hp}/{soul.max_hp}",
                   (24, 18), (240, 240, 240))
        self._bar(surface, pygame.Rect(24, 58, 260, 14), soul.hp / soul.max_hp,
                  (235, 60, 70))

        remaining = max(0, math.ceil(config.BATTLE_DURATION - battle.elapsed))
        timer_image = self.font_big.render(f"{remaining:02d}", True, (240, 240, 240))
        surface.blit(timer_image, timer_image.get_rect(topright=(config.WIDTH - 24, 18)))

        self._text(surface, self.font_small, f"PHASE {battle.phase}/3",
                   (config.WIDTH // 2, 24), (200, 200, 210), center=True)

        if battle.message and battle.message_timer > 0.0:
            alpha = int(255 * min(1.0, battle.message_timer * 2.0))
            self._text(surface, self.font_medium, battle.message,
                       (config.WIDTH // 2, config.HEIGHT // 2 - 130),
                       (255, 255, 255, alpha), center=True)

        if not battle.music_ok:
            self._text(surface, self.font_small,
                       "MEGALOVANIA.mp3 introuvable : musique muette",
                       (24, config.HEIGHT - 34), (160, 160, 160))

        if battle.state in ("victory", "defeat"):
            overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 175))
            surface.blit(overlay, (0, 0))
            if battle.state == "victory":
                title, title_color = "YOU WON!", (120, 240, 140)
                stats = f"HP restants : {soul.hp}/{soul.max_hp}"
            else:
                title, title_color = "GAME OVER", (240, 70, 70)
                stats = f"Temps survécu : {min(battle.elapsed, config.BATTLE_DURATION):.1f} s"
            self._text(surface, self.font_big, title,
                       (config.WIDTH // 2, config.HEIGHT // 2 - 90), title_color, center=True)
            self._text(surface, self.font_medium, stats,
                       (config.WIDTH // 2, config.HEIGHT // 2 - 20),
                       (220, 220, 220), center=True)
            self._text(surface, self.font_medium, "ENTRÉE : recommencer    ÉCHAP : quitter",
                       (config.WIDTH // 2, config.HEIGHT // 2 + 40),
                       (200, 200, 200), center=True)
        return surface

    def draw_title(self, time):
        surface = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        self._text(surface, self.font_big, "SANS BATTLE 3D",
                   (config.WIDTH // 2, 150), (240, 70, 80), center=True)
        self._text(surface, self.font_medium, "Survis 60 secondes contre Sans",
                   (config.WIDTH // 2, 225), (210, 210, 220), center=True)
        blink = int(255 * (0.55 + 0.45 * math.sin(time * 4.0)))
        self._text(surface, self.font_medium, "ENTRÉE pour commencer",
                   (config.WIDTH // 2, config.HEIGHT - 190),
                   (255, 255, 255, blink), center=True)
        self._text(surface, self.font_small,
                   "ZQSD / Flèches : déplacer     ÉCHAP : quitter",
                   (config.WIDTH // 2, config.HEIGHT - 130),
                   (180, 180, 190), center=True)
        return surface
