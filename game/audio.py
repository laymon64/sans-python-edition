"""Gestion audio : musique et effets sonores.

Les effets sonores sont synthétisés procéduralement avec numpy : aucun
fichier son externe n'est nécessaire. La musique (MEGALOVANIA.mp3) est
chargée depuis la racine du projet si le fichier est présent.
"""

import os

import numpy as np
import pygame

from . import config

SAMPLE_RATE = 44100


def _envelope(t, attack=0.01, release=0.2):
    """Envelope simple attaque/décroissance exponentielle."""
    env = np.minimum(t / max(attack, 1e-4), 1.0)
    return env * np.exp(-t / max(release, 1e-4))


def _sine(freq, t):
    return np.sin(2.0 * np.pi * freq * t)


def _square(freq, t):
    return np.sign(_sine(freq, t))


def _sweep(f0, f1, duration, wave="sine"):
    """Balayage de fréquence de f0 vers f1."""
    t = np.arange(int(SAMPLE_RATE * duration)) / SAMPLE_RATE
    freq = np.linspace(f0, f1, len(t))
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    if wave == "square":
        return np.sign(np.sin(phase))
    if wave == "saw":
        return 2.0 * ((phase / (2.0 * np.pi)) % 1.0) - 1.0
    return np.sin(phase)


def _noise(duration):
    t = np.arange(int(SAMPLE_RATE * duration)) / SAMPLE_RATE
    return np.random.default_rng(1234).uniform(-1.0, 1.0, len(t)), t


def _arpeggio(notes, note_duration, wave="square"):
    """Arpège de notes (fréquences en Hz)."""
    parts = []
    for freq in notes:
        t = np.arange(int(SAMPLE_RATE * note_duration)) / SAMPLE_RATE
        if wave == "square":
            parts.append(_square(freq, t))
        elif wave == "saw":
            parts.append(2.0 * ((freq * t) % 1.0) - 1.0)
        else:
            parts.append(_sine(freq, t))
        parts.append(np.zeros(int(SAMPLE_RATE * 0.015)))
    return np.concatenate(parts)


class AudioManager:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        self.music_loaded = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
                pygame.mixer.init()
            self.enabled = True
        except pygame.error:
            self.enabled = False
        if self.enabled:
            self._build_sounds()

    # --- Construction des SFX ----------------------------------------------

    def _build_sounds(self):
        builders = {
            "shoot": self._make_shoot,
            "hurt": self._make_hurt,
            "blaster_charge": self._make_blaster_charge,
            "blaster_fire": self._make_blaster_fire,
            "phase": self._make_phase,
            "victory": self._make_victory,
            "defeat": self._make_defeat,
            "select": self._make_select,
        }
        for name, builder in builders.items():
            try:
                self.sounds[name] = builder()
            except Exception:
                pass

    def _to_sound(self, samples, volume=0.6):
        samples = samples / max(1e-6, np.max(np.abs(samples)))
        samples = (samples * volume * 32767).astype(np.int16)
        init = pygame.mixer.get_init()
        if init and init[2] == 2:
            samples = np.column_stack([samples, samples])
        return pygame.sndarray.make_sound(samples)

    def _make_shoot(self):
        noise, t = _noise(0.18)
        sweep = _sweep(900.0, 200.0, 0.18)
        return self._to_sound((noise * 0.6 + sweep * 0.4) * _envelope(t, 0.005, 0.06), 0.35)

    def _make_hurt(self):
        return self._to_sound(_sweep(420.0, 110.0, 0.32, "square") * _envelope(
            np.arange(int(SAMPLE_RATE * 0.32)) / SAMPLE_RATE, 0.005, 0.12), 0.5)

    def _make_blaster_charge(self):
        duration = config.BLASTER_TELEGRAPH_TIME
        t = np.arange(int(SAMPLE_RATE * duration)) / SAMPLE_RATE
        samples = _sweep(180.0, 950.0, duration) * (t / duration) ** 2
        return self._to_sound(samples, 0.25)

    def _make_blaster_fire(self):
        noise, t = _noise(0.45)
        thump = _sweep(90.0, 40.0, 0.45)
        samples = (noise * 0.5 + thump * 0.8) * _envelope(t, 0.004, 0.12)
        return self._to_sound(samples, 0.55)

    def _make_phase(self):
        return self._to_sound(_arpeggio([523.25, 659.25, 783.99, 1046.5], 0.09), 0.4)

    def _make_victory(self):
        notes = [523.25, 659.25, 783.99, 1046.5, 783.99, 1046.5, 1318.5]
        return self._to_sound(_arpeggio(notes, 0.14), 0.5)

    def _make_defeat(self):
        notes = [392.0, 349.23, 311.13, 233.08]
        return self._to_sound(_arpeggio(notes, 0.22, "saw"), 0.45)

    def _make_select(self):
        t = np.arange(int(SAMPLE_RATE * 0.08)) / SAMPLE_RATE
        return self._to_sound(_sine(880.0, t) * _envelope(t, 0.004, 0.03), 0.3)

    # --- Lecture -------------------------------------------------------------

    def play(self, name):
        if not self.enabled:
            return
        sound = self.sounds.get(name)
        if sound is not None:
            sound.play()

    def load_music(self, path=None):
        if not self.enabled:
            return False
        path = path or config.MUSIC_PATH
        if not os.path.isfile(path):
            return False
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.55)
            self.music_loaded = True
            return True
        except pygame.error:
            self.music_loaded = False
            return False

    def play_music(self):
        if self.enabled and self.music_loaded:
            pygame.mixer.music.play(-1)

    def stop_music(self):
        if self.enabled:
            pygame.mixer.music.stop()
