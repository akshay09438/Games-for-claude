"""
systems/sound.py — Synthesised 8-bit square-wave sound effects.
No external files or numpy required. Module-level singleton: import and use sounds.play("name").
"""
import array
import math
import pygame

_RATE = 22050


def _square(freq: float, dur: float, vol: float = 0.25) -> pygame.mixer.Sound:
    n = int(_RATE * dur)
    buf = array.array('h', [0] * n)
    amp = int(32767 * vol)
    period = _RATE / max(freq, 1)
    for i in range(n):
        buf[i] = amp if (i % period) < period / 2 else -amp
    return pygame.mixer.Sound(buffer=buf)


def _sweep(f0: float, f1: float, dur: float, vol: float = 0.25) -> pygame.mixer.Sound:
    n = int(_RATE * dur)
    buf = array.array('h', [0] * n)
    amp = int(32767 * vol)
    for i in range(n):
        t = i / n
        freq = f0 + (f1 - f0) * t
        period = _RATE / max(freq, 1)
        buf[i] = amp if (i % period) < period / 2 else -amp
    return pygame.mixer.Sound(buffer=buf)


def _arpeggio(freqs: list, note_dur: float, vol: float = 0.25) -> pygame.mixer.Sound:
    n_per = int(_RATE * note_dur)
    total = n_per * len(freqs)
    buf = array.array('h', [0] * total)
    amp = int(32767 * vol)
    for ni, freq in enumerate(freqs):
        period = _RATE / max(freq, 1)
        for i in range(n_per):
            idx = ni * n_per + i
            fade = 1.0 - i / n_per * 0.3
            buf[idx] = int(amp * fade) if (i % period) < period / 2 else -int(amp * fade)
    return pygame.mixer.Sound(buffer=buf)


class SoundSystem:
    def __init__(self):
        self._enabled = False
        self._sounds: dict = {}
        try:
            pygame.mixer.init(frequency=_RATE, size=-16, channels=1, buffer=512)
            self._sounds = {
                "jump":        _sweep(180, 480, 0.12, 0.22),
                "coin":        _sweep(800, 1200, 0.08, 0.18),
                "stomp":       _square(140, 0.10, 0.28),
                "death":       _sweep(440, 80, 0.70, 0.22),
                "powerup":     _arpeggio([200, 267, 320, 400, 534, 640], 0.09, 0.22),
                "fireball":    _square(280, 0.06, 0.18),
                "brick_break": _sweep(300, 120, 0.12, 0.22),
                "grow":        _arpeggio([160, 200, 267, 320], 0.10, 0.20),
            }
            self._enabled = True
        except Exception:
            pass   # no audio hardware — run silently

    def play(self, name: str) -> None:
        if not self._enabled:
            return
        s = self._sounds.get(name)
        if s:
            s.play()


# Module-level singleton — import and call sounds.play("jump") anywhere
sounds = SoundSystem()
