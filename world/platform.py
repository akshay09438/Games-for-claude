"""world/platform.py — Moving platform: horizontal or vertical patrol."""
import pygame
import settings as S


class MovingPlatform:
    """Solid platform that patrols between two points.
    Stored in level.tiles (collision) AND level._moving_platforms (update).
    """
    solid = True

    def __init__(self, world_x: float, world_y: float,
                 width_tiles: int, mode: str, travel_tiles: int,
                 sprites: dict):
        self.world_x   = float(world_x)
        self.world_y   = float(world_y)
        self._origin_x = float(world_x)
        self._origin_y = float(world_y)
        self.mode      = mode           # "horizontal" | "vertical"
        self.travel    = travel_tiles * S.TILE_SIZE
        self.sprites   = sprites
        self.dead      = False          # culling compatibility

        ts = S.TILE_SIZE
        self.rect = pygame.Rect(int(world_x), int(world_y),
                                width_tiles * ts, ts)
        self._speed = 55.0 if mode == "horizontal" else 38.0
        self._dir   = 1
        self.delta_x = 0.0
        self.delta_y = 0.0

    def update(self, dt: float):
        old_x, old_y = self.world_x, self.world_y

        if self.mode == "horizontal":
            self.world_x += self._speed * self._dir * dt
            offset = self.world_x - self._origin_x
            if abs(offset) >= self.travel:
                self._dir    *= -1
                self.world_x  = self._origin_x + self.travel * (1 if offset > 0 else -1)
        else:
            self.world_y += self._speed * self._dir * dt
            offset = self.world_y - self._origin_y
            if abs(offset) >= self.travel:
                self._dir    *= -1
                self.world_y  = self._origin_y + self.travel * (1 if offset > 0 else -1)

        self.delta_x = self.world_x - old_x
        self.delta_y = self.world_y - old_y
        self.rect.x  = int(self.world_x)
        self.rect.y  = int(self.world_y)

    def on_hit_from_below(self, entity):
        pass   # platforms aren't breakable

    def draw(self, screen: pygame.Surface, camera_x: float):
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx > S.SCREEN_WIDTH + self.rect.width or sx < -self.rect.width:
            return
        ts   = S.TILE_SIZE
        n    = self.rect.width // ts
        surf = self.sprites.get("brick")
        for i in range(n):
            if surf:
                screen.blit(surf, (sx + i * ts, sy))
            else:
                pygame.draw.rect(screen, (140, 60, 20),
                                 (sx + i * ts, sy, ts, ts))


# Backwards-compat alias
Platform = MovingPlatform
