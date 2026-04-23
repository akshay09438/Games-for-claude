"""
physics.py — AABB collision resolution between an entity and a list of tiles.
Resolves X axis first, then Y axis to avoid corner-sticking artefacts.
"""
import pygame
import settings as S


def resolve_tile_collisions(entity, tiles: list) -> None:
    """
    Mutates entity.rect, entity.world_x, entity.world_y,
    entity.vel_x, entity.vel_y, entity.on_ground.

    entity must have:
        rect       pygame.Rect  (world-space)
        vel_x      float
        vel_y      float
        on_ground  bool
    """
    entity.on_ground = False

    # ── X axis ────────────────────────────────────────────────────────────────
    entity.rect.x = int(entity.world_x)
    for tile in tiles:
        if not tile.solid:
            continue
        tr = tile.rect
        if entity.rect.colliderect(tr):
            # Compute overlap depths on each axis.
            # Only treat as a wall (side) collision when Y overlap exceeds X overlap.
            # If X overlap >= Y overlap the entity is landing/leaving from above/below
            # — let the Y pass handle it instead of wrongly stopping horizontal movement.
            x_overlap = (min(entity.rect.right,  tr.right)
                         - max(entity.rect.left,  tr.left))
            y_overlap = (min(entity.rect.bottom, tr.bottom)
                         - max(entity.rect.top,   tr.top))
            if y_overlap <= x_overlap:
                continue
            if entity.vel_x > 0:
                entity.rect.right = tr.left
                entity.vel_x = 0
            elif entity.vel_x < 0:
                entity.rect.left = tr.right
                entity.vel_x = 0
    entity.world_x = float(entity.rect.x)

    # ── Y axis ────────────────────────────────────────────────────────────────
    entity.rect.y = int(entity.world_y)
    for tile in tiles:
        if not tile.solid:
            continue
        tr = tile.rect
        if entity.rect.colliderect(tr):
            if entity.vel_y > 0:
                entity.rect.bottom = tr.top
                entity.vel_y = 0
                entity.on_ground = True
            elif entity.vel_y < 0:
                entity.rect.top = tr.bottom
                entity.vel_y = 0
                # Hitting a block from below
                if hasattr(tile, 'on_hit_from_below'):
                    tile.on_hit_from_below(entity)
    entity.world_y = float(entity.rect.y)
