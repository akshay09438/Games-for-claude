"""entities/item.py — Mushroom and FireFlower power-up items."""
import pygame
import settings as S
from systems.physics import resolve_tile_collisions


class Mushroom:
    """Slides out of a hit question block, moves along ground."""

    def __init__(self, world_x: float, world_y: float, sprites: dict):
        self.world_x  = float(world_x)
        self.world_y  = float(world_y)
        self.vel_x    = 80.0    # slides right
        self.vel_y    = 0.0
        self.on_ground = False
        self.dead     = False
        self.sprites  = sprites
        ts = S.TILE_SIZE
        self.rect = pygame.Rect(int(world_x), int(world_y), ts, ts)

    def update(self, dt: float, mario, tiles: list) -> int:
        self.vel_y += S.GRAVITY * dt
        self.vel_y  = min(self.vel_y, 600)
        self.world_x += self.vel_x * dt
        self.world_y += self.vel_y * dt
        self.rect.x = int(self.world_x)
        self.rect.y = int(self.world_y)
        resolve_tile_collisions(self, tiles)
        self.world_x = float(self.rect.x)
        self.world_y = float(self.rect.y)

        if self.rect.colliderect(mario.rect) and not mario.dead:
            self.dead = True
            from systems.sound import sounds
            sounds.play("powerup")
            mario.grow()
            return 0

        if self.world_y > S.SCREEN_HEIGHT + 64:
            self.dead = True
        return 0

    def reverse(self):
        self.vel_x = -self.vel_x

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -64 or sx > S.SCREEN_WIDTH + 64:
            return
        surf = self.sprites.get("mushroom")
        if surf:
            screen.blit(surf, (sx, sy))


class FireFlower:
    """Sits on top of hit block; Mario walks into it."""

    def __init__(self, world_x: float, world_y: float, sprites: dict):
        self.world_x = float(world_x)
        self.world_y = float(world_y)
        self.dead    = False
        self.sprites = sprites
        ts = S.TILE_SIZE
        self.rect = pygame.Rect(int(world_x), int(world_y), ts, ts)
        self._anim_t = 0.0
        self._frame  = 0

    def update(self, dt: float, mario, tiles: list) -> int:
        self._anim_t += dt
        if self._anim_t >= 0.2:
            self._anim_t = 0.0
            self._frame  = (self._frame + 1) % 2

        if self.rect.colliderect(mario.rect) and not mario.dead:
            self.dead = True
            from systems.sound import sounds
            sounds.play("powerup")
            mario.become_fire()
            return 0

        return 0

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -64 or sx > S.SCREEN_WIDTH + 64:
            return
        surf = self.sprites.get("fire_flower")
        if surf:
            screen.blit(surf, (sx, sy))
