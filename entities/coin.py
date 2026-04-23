"""entities/coin.py — Spinning collectible coin."""
import pygame
import settings as S


class Coin:
    def __init__(self, world_x: float, world_y: float, sprites: dict,
                 vel_y: float = 0.0):
        self.world_x  = float(world_x)
        self.world_y  = float(world_y)
        self.vel_y    = vel_y
        self.dead     = False
        self.sprites  = sprites
        self._anim_t  = 0.0
        self._frame   = 0
        self._gravity = (vel_y != 0)   # ejected coins fall back
        self._landed  = False
        self._land_y  = world_y        # rest position
        w = S.TILE_SIZE // 2
        self.rect = pygame.Rect(int(world_x), int(world_y), w, w)

    def update(self, dt: float, mario) -> int:
        if self._gravity and not self._landed:
            self.vel_y += S.GRAVITY * dt * 0.5
            self.world_y += self.vel_y * dt
            if self.world_y >= self._land_y:
                self.world_y = self._land_y
                self._landed = True

        self._anim_t += dt
        if self._anim_t >= 0.12:
            self._anim_t = 0.0
            self._frame  = (self._frame + 1) % 3

        self.rect.x = int(self.world_x)
        self.rect.y = int(self.world_y)

        if self.rect.colliderect(mario.rect) and not mario.dead:
            self.dead = True
            from systems.sound import sounds
            sounds.play("coin")
            mario.add_score(S.SCORE_COIN)
            if mario.particles:
                mario.particles.add_coin_popup(self.world_x, self.world_y)
            return S.SCORE_COIN

        if self.world_y > S.SCREEN_HEIGHT + 64:
            self.dead = True

        return 0

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -32 or sx > S.SCREEN_WIDTH + 32:
            return
        key  = f"coin_spin{self._frame + 1}"
        surf = self.sprites.get(key) or self.sprites.get("coin")
        if surf:
            screen.blit(surf, (sx, sy))
