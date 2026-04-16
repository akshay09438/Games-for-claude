"""
platform.py — A horizontal strip of ground tiles.
"""
import pygame
import settings as S
from world.tile import GroundTile


class Platform:
    """A horizontal run of ground tiles."""
    def __init__(self, world_x: float, world_y: float, tile_count: int, sprites: dict):
        self.tiles = [
            GroundTile(world_x + i * S.TILE_SIZE, world_y, sprites)
            for i in range(tile_count)
        ]
        self.world_x   = world_x
        self.world_y   = world_y
        self.width     = tile_count * S.TILE_SIZE

    @property
    def rect(self):
        """Bounding rect for quick culling."""
        return pygame.Rect(
            int(self.world_x), int(self.world_y),
            self.width, S.TILE_SIZE
        )

    def draw(self, screen: pygame.Surface, camera_x: float):
        for t in self.tiles:
            t.draw(screen, camera_x)
