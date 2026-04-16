"""
entities/heart.py — Falling rainbow heart collectibles.
"""
import pygame
import random
import math
import settings as S


class Heart:
    _hue_counter = 0   # class-level so hearts cycle colours

    def __init__(self, world_x, world_y, sprites):
        self.world_x  = float(world_x)
        self.world_y  = float(world_y)
        self.speed    = random.uniform(S.HEART_SPEED_MIN, S.HEART_SPEED_MAX)
        self._drift_amp   = random.uniform(20, 50)
        self._drift_freq  = random.uniform(1.0, 2.5)
        self._drift_phase = random.uniform(0, math.pi * 2)
        self._time    = 0.0
        self.dead     = False
        self.sprites  = sprites

        # Cycle through 12 hue buckets
        self._hue_idx = Heart._hue_counter % 12
        Heart._hue_counter += 1

        self.rect = pygame.Rect(int(world_x), int(world_y), 24, 24)

    def update(self, dt: float, mario) -> int:
        self._time   += dt
        self.world_y += self.speed * dt
        self.world_x += self._drift_amp * math.sin(
            self._drift_freq * self._time + self._drift_phase
        ) * dt

        self.rect.x = int(self.world_x)
        self.rect.y = int(self.world_y)

        # Collect
        if self.rect.colliderect(mario.rect) and not mario.dead:
            self.dead = True
            if mario.particles:
                mario.particles.add_sparkle(self.world_x + 12, self.world_y + 12)
            return S.SCORE_HEART

        # Off-screen below
        if self.world_y > S.SCREEN_HEIGHT + 32:
            self.dead = True

        return 0

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -32 or sx > S.SCREEN_WIDTH + 32:
            return
        key = f"heart_{self._hue_idx}"
        surf = self.sprites.get(key)
        if surf:
            screen.blit(surf, (sx, sy))
        else:
            pygame.draw.circle(screen, (255, 50, 100), (sx + 12, sy + 12), 12)
