"""
tile.py — Brick, question block, empty brick, ground, pipe tiles.
"""
import pygame
import settings as S


class Tile:
    """Base tile — a solid or non-solid rect in world space."""
    solid = True

    def __init__(self, world_x: float, world_y: float, kind: str, sprites: dict):
        self.world_x = world_x
        self.world_y = world_y
        self.kind    = kind
        self.sprites = sprites
        ts = S.TILE_SIZE
        # Pipes are 2 tiles wide
        w = ts * 2 if kind in ("pipe_top", "pipe_body") else ts
        self.rect = pygame.Rect(int(world_x), int(world_y), w, ts)
        self.dead = False

    def on_hit_from_below(self, entity):
        pass   # override in subclasses

    def update(self, dt: float):
        pass

    def draw(self, screen: pygame.Surface, camera_x: float):
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        # Only draw if on screen (±1 tile padding)
        if sx > S.SCREEN_WIDTH + S.TILE_SIZE or sx < -S.TILE_SIZE * 3:
            return
        key = self.kind
        if key in self.sprites:
            screen.blit(self.sprites[key], (sx, sy))
        else:
            pygame.draw.rect(screen, (150, 75, 0), (sx, sy, self.rect.width, self.rect.height))


class BrickTile(Tile):
    def __init__(self, wx, wy, sprites, particles=None):
        super().__init__(wx, wy, "brick", sprites)
        self.particles = particles

    def on_hit_from_below(self, entity):
        """Big/Fire Mario can break bricks; Small cannot."""
        from entities.mario import Mario
        if not isinstance(entity, Mario):
            return
        if entity.form in ("big", "fire"):
            self.dead = True
            if self.particles:
                self.particles.add_block_debris(
                    self.world_x + S.TILE_SIZE // 2,
                    self.world_y
                )
            entity.add_score(S.SCORE_BRICK_BREAK)
            from systems.sound import sounds
            sounds.play("brick_break")
        else:
            pass


class QuestionTile(Tile):
    def __init__(self, wx, wy, sprites, particles=None, contents="coin", on_spawn=None):
        super().__init__(wx, wy, "question", sprites)
        self.particles = particles
        self.hit = False
        self.contents = contents
        self._on_spawn = on_spawn   # callable(item_type, wx, wy) or None

    def on_hit_from_below(self, entity):
        from entities.mario import Mario
        if self.hit or not isinstance(entity, Mario):
            return
        self.hit = True
        self.kind = "question_hit"
        from systems.sound import sounds

        if self.contents in ("mushroom", "fire_flower"):
            if self._on_spawn:
                self._on_spawn(self.contents,
                               self.world_x,
                               self.world_y - S.TILE_SIZE)
        else:
            entity.add_score(S.SCORE_QUESTION_HIT)
            sounds.play("coin")
            if self.particles:
                self.particles.add_coin_popup(
                    self.world_x + S.TILE_SIZE // 2,
                    self.world_y - S.TILE_SIZE
                )
            entity.add_score(S.SCORE_COIN)


class GroundTile(Tile):
    solid = True
    def __init__(self, wx, wy, sprites):
        super().__init__(wx, wy, "ground", sprites)


class PipeTile(Tile):
    """A static pipe (2 tiles wide, variable height). Not breakable."""
    def __init__(self, wx, wy, height_tiles: int, sprites):
        super().__init__(wx, wy, "pipe_top", sprites)
        self.height_tiles = height_tiles
        ts = S.TILE_SIZE
        self.rect = pygame.Rect(int(wx), int(wy), ts * 2, ts * height_tiles)

    def draw(self, screen: pygame.Surface, camera_x: float):
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx > S.SCREEN_WIDTH + S.TILE_SIZE * 2 or sx < -S.TILE_SIZE * 3:
            return
        ts = S.TILE_SIZE
        # Top cap
        if "pipe_top" in self.sprites:
            screen.blit(self.sprites["pipe_top"], (sx, sy))
        # Body
        for i in range(1, self.height_tiles):
            if "pipe_body" in self.sprites:
                screen.blit(self.sprites["pipe_body"], (sx, sy + i * ts))
