"""
entities/fireball.py — Mario's fireball projectile.
"""
import pygame
import settings as S


class Fireball:
    MAX_BOUNCES = 3

    def __init__(self, world_x, world_y, direction, sprites):
        self.world_x   = float(world_x)
        self.world_y   = float(world_y)
        self.vel_x     = S.FIREBALL_SPEED * direction
        self.vel_y     = 200.0
        self.dead      = False
        self._bounces  = 0
        self.sprites   = sprites
        self.rect      = pygame.Rect(int(world_x), int(world_y), 16, 16)

    def update(self, dt: float, tiles: list):
        self.vel_y += S.GRAVITY * dt * 0.5
        self.world_x += self.vel_x * dt
        self.world_y += self.vel_y * dt
        self.rect.x  = int(self.world_x)
        self.rect.y  = int(self.world_y)

        # Bounce off ground
        if self.world_y + 16 >= S.GROUND_Y:
            self.world_y = S.GROUND_Y - 16
            self.rect.y  = int(self.world_y)   # sync before tile loop to avoid GroundTile hit
            self.vel_y   = -250
            self._bounces += 1
            if self._bounces >= self.MAX_BOUNCES:
                self.dead = True

        # Bounce off tiles
        for tile in tiles:
            if not tile.solid:
                continue
            if self.rect.colliderect(tile.rect):
                if self.vel_x > 0:
                    self.vel_x = -abs(self.vel_x)
                else:
                    self.vel_x = abs(self.vel_x)
                self.dead = True
                break

        # Off-screen cull
        if self.world_x < -100 or self.world_x > 99999:
            self.dead = True

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        surf = self.sprites.get("fireball")
        if surf:
            screen.blit(surf, (sx, sy))
        else:
            pygame.draw.circle(screen, (255,120,0), (sx+8, sy+8), 8)
