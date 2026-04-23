"""entities/piranha.py — Piranha Plant: bobs in/out of pipe tops."""
import pygame
import settings as S


class Piranha:
    RETRACTED = "retracted"
    RISING    = "rising"
    EXTENDED  = "extended"
    FALLING   = "falling"

    _T_RETRACT = 1.0
    _T_RISE    = 0.4
    _T_EXTEND  = 1.0
    _T_FALL    = 0.4

    def __init__(self, world_x: float, pipe_top_y: float, sprites: dict):
        self.world_x     = float(world_x)
        self._pipe_top   = float(pipe_top_y)
        self.world_y     = float(pipe_top_y)   # starts hidden
        self.sprites     = sprites
        self.dead        = False
        self._state      = self.RETRACTED
        self._timer      = self._T_RETRACT
        self._h          = S.TILE_SIZE * 1.5   # visible plant height
        self.rect        = pygame.Rect(
            int(world_x) + S.TILE_SIZE // 4,   # centered in pipe
            int(pipe_top_y),
            S.TILE_SIZE // 2,
            int(self._h)
        )

    def update(self, dt: float, tiles: list):
        self._timer -= dt
        if self._timer <= 0:
            if self._state == self.RETRACTED:
                self._state = self.RISING
                self._timer = self._T_RISE
            elif self._state == self.RISING:
                self._state = self.EXTENDED
                self._timer = self._T_EXTEND
            elif self._state == self.EXTENDED:
                self._state = self.FALLING
                self._timer = self._T_FALL
            else:
                self._state = self.RETRACTED
                self._timer = self._T_RETRACT

        if self._state == self.RISING:
            t = 1.0 - self._timer / self._T_RISE
            self.world_y = self._pipe_top - self._h * t
        elif self._state == self.EXTENDED:
            self.world_y = self._pipe_top - self._h
        elif self._state == self.FALLING:
            t = self._timer / self._T_FALL
            self.world_y = self._pipe_top - self._h * t
        else:
            self.world_y = self._pipe_top

        self.rect.y = int(self.world_y)

    def check_mario_collision(self, mario) -> int:
        if self.dead or self._state == self.RETRACTED:
            return 0
        if self.rect.colliderect(mario.rect):
            mario.take_damage()
        return 0

    def check_fireball(self, fb) -> int:
        if self.dead or self._state == self.RETRACTED:
            return 0
        if self.rect.colliderect(fb.rect):
            fb.dead   = True
            self.dead = True
            return S.SCORE_FIREBALL_KILL
        return 0

    def reverse(self):
        pass   # piranhas don't move, but level.py calls reverse() on all enemies

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead or self._state == self.RETRACTED:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -64 or sx > S.SCREEN_WIDTH + 64:
            return
        key  = "piranha_out" if self._state in (self.EXTENDED, self.RISING) else "piranha_in"
        surf = self.sprites.get(key)
        if surf:
            screen.blit(surf, (sx, sy))
        else:
            pygame.draw.rect(screen, (20,160,20),
                             (sx, sy, S.TILE_SIZE // 2, int(self._h)))
