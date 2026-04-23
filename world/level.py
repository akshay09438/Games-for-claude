"""
world/level.py — Infinite procedural level spawner.

Generates hand-crafted platform chunks and picks them randomly as Mario
scrolls right. Manages enemies and clouds. Difficulty scales via gap chunks
introduced after the first several normal chunks.
"""
import pygame
import random
import settings as S
from world.tile     import BrickTile, QuestionTile, GroundTile, PipeTile
from world.platform import Platform
from entities.goomba import Goomba
from entities.koopa  import Koopa


# ── Chunk definitions ─────────────────────────────────────────────────────────
# Each chunk is a dict:
#   "cmds" — list of commands relative to chunk origin:
#       ("platform", rel_x, rel_y, tile_count)
#       ("brick",    rel_x, rel_y)
#       ("question", rel_x, rel_y)
#       ("pipe",     rel_x, height_tiles)
#       ("goomba",   rel_x, rel_y_offset_from_ground)
#       ("koopa",    rel_x)
#       ("red_koopa",rel_x)
#   "gaps" — list of (start_tile_index, end_tile_index) pairs where
#             ground tiles are absent (exclusive end: range [start, end) ).

CHUNK_WIDTH = 30   # in tiles

NORMAL_CHUNKS = [
    # Chunk A — flat run with question blocks
    {"cmds": [
        ("question",  4, -4),
        ("question",  5, -4),
        ("question",  6, -4),
        ("brick",     8, -4),
        ("brick",     9, -4),
        ("goomba",   12, 0),
        ("goomba",   20, 0),
    ], "gaps": []},

    # Chunk B — low staircase platforms
    {"cmds": [
        ("platform",  2, -2, 4),
        ("platform",  8, -4, 4),
        ("platform", 16, -2, 4),
        ("brick",     4, -5),
        ("brick",     5, -5),
        ("question",  6, -5),
        ("goomba",   10, 0),
        ("koopa",    22),
    ], "gaps": []},

    # Chunk C — two short pipes
    {"cmds": [
        ("pipe",      4, 2),
        ("pipe",     14, 2),
        ("question",  9, -4),
        ("question", 10, -4),
        ("goomba",    2,  0),
        ("koopa",    20),
    ], "gaps": []},

    # Chunk D — floating islands
    {"cmds": [
        ("platform",  2, -3, 4),
        ("platform",  9, -3, 4),
        ("platform", 17, -3, 4),
        ("question",  4, -6),
        ("brick",    10, -6),
        ("brick",    11, -6),
        ("goomba",   12, 0),
        ("koopa",    25),
    ], "gaps": []},

    # Chunk E — question block heaven
    {"cmds": [
        ("question",  3, -4),
        ("question",  5, -4),
        ("question",  7, -4),
        ("question",  9, -4),
        ("question", 11, -4),
        ("goomba",    4,  0),
        ("goomba",   16,  0),
        ("koopa",    24),
    ], "gaps": []},

    # Chunk F — open run enemies only
    {"cmds": [
        ("goomba",  3,  0),
        ("goomba",  8,  0),
        ("goomba", 13,  0),
        ("goomba", 18,  0),
        ("koopa",  24),
    ], "gaps": []},

    # Chunk G — elevated platform
    {"cmds": [
        ("platform",  2, -3, 8),
        ("question",  4, -6),
        ("brick",     5, -6),
        ("brick",     6, -6),
        ("question",  7, -6),
        ("goomba",   18, 0),
        ("red_koopa", 25),
    ], "gaps": []},

    # Chunk H — zigzag easy
    {"cmds": [
        ("platform",  1, -2, 4),
        ("platform",  7, -3, 4),
        ("platform", 14, -2, 4),
        ("platform", 21, -3, 4),
        ("goomba",    4, -2),
        ("koopa",    18),
    ], "gaps": []},

    # Chunk I — single pipe with enemies
    {"cmds": [
        ("pipe",      8, 2),
        ("goomba",    3, 0),
        ("goomba",   14, 0),
        ("goomba",   20, 0),
        ("question",  5, -4),
        ("brick",    12, -4),
    ], "gaps": []},
]

GAP_CHUNKS = [
    # Chunk J — warning blocks then 3-tile pit
    {"cmds": [
        ("question",  7, -4),
        ("question",  8, -4),
        ("goomba",    3,  0),
        ("goomba",   20,  0),
    ], "gaps": [(11, 14)]},

    # Chunk K — double pit
    {"cmds": [
        ("brick",     3, -4),
        ("question", 14, -4),
        ("goomba",    2,  0),
        ("koopa",    22),
    ], "gaps": [(6, 9), (17, 20)]},

    # Chunk L — platform bridge over pit (safe path = jump up, fail = fall)
    {"cmds": [
        ("platform",  9, -3, 5),
        ("question", 10, -6),
        ("brick",    12, -6),
        ("goomba",    2,  0),
        ("red_koopa", 24),
    ], "gaps": [(10, 13)]},

    # Chunk M — wide 4-tile pit (need sprint or good timing)
    {"cmds": [
        ("brick",     4, -4),
        ("brick",     5, -4),
        ("question", 22, -4),
        ("koopa",    24),
    ], "gaps": [(9, 13)]},

    # Chunk N — pipe before a pit (classic Mario)
    {"cmds": [
        ("pipe",      5, 2),
        ("question", 15, -4),
        ("goomba",    2,  0),
        ("goomba",   20,  0),
    ], "gaps": [(13, 16)]},
]


class Cloud:
    def __init__(self, world_x, world_y, sprites):
        self.world_x = float(world_x)
        self.world_y = float(world_y)
        self.sprites = sprites

    def update(self, dt: float):
        self.world_x -= S.CLOUD_SPEED * dt

    def draw(self, screen, camera_x):
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -96 or sx > S.SCREEN_WIDTH + 96:
            return
        surf = self.sprites.get("cloud")
        if surf:
            screen.blit(surf, (sx, sy))
        else:
            pygame.draw.ellipse(screen, (255,255,255), (sx, sy, 64, 32))


class Level:
    def __init__(self, sprites: dict, particles):
        self.sprites   = sprites
        self.particles = particles

        self.tiles:   list = []
        self.enemies: list = []
        self.clouds:  list = []

        self._chunk_right    = 0.0
        self._cull_left      = -200.0
        self._cull_counter   = 0
        self._chunks_spawned = 0
        self._visible_cache: list = []

    # ── Initial world ─────────────────────────────────────────────────────────
    def generate_initial(self, screen_width: int):
        self._chunk_right = 0.0
        while self._chunk_right < screen_width * 2:
            self._spawn_chunk()

        for _ in range(5):
            wx = random.randint(0, screen_width)
            wy = random.randint(40, S.SCREEN_HEIGHT // 3)
            self.clouds.append(Cloud(wx, wy, self.sprites))

    # ── Update ────────────────────────────────────────────────────────────────
    def update(self, dt: float, mario, camera_x: float) -> int:
        score = 0
        screen_right = camera_x + S.SCREEN_WIDTH

        while self._chunk_right < screen_right + S.SCREEN_WIDTH:
            self._spawn_chunk()

        self._cull_counter += 1
        if self._cull_counter >= 60:
            self._cull_counter = 0
            cull_x = camera_x - S.SCREEN_WIDTH
            self.tiles   = [t for t in self.tiles
                            if t.world_x > cull_x]
            self.enemies = [e for e in self.enemies
                            if not e.dead
                            and e.world_x > cull_x
                            and e.world_y < S.SCREEN_HEIGHT + 200]

        self._visible_cache = self._visible_tiles(camera_x)
        visible_tiles = self._visible_cache
        for e in self.enemies:
            e.update(dt, visible_tiles)
            score += e.check_mario_collision(mario)

            if (hasattr(e, 'vel_x') and e.vel_x == 0
                    and not getattr(e, '_squished', False)
                    and not e.dead):
                from entities.koopa import Koopa
                if isinstance(e, Koopa) and e.state in (Koopa.SHELL, Koopa.SLIDE):
                    pass
                else:
                    e.reverse()

            for fb in mario.get_fireballs():
                score += e.check_fireball(fb)

        for e in self.enemies:
            from entities.koopa import Koopa
            if isinstance(e, Koopa) and e.state == Koopa.SLIDE:
                for other in self.enemies:
                    if other is not e and not other.dead:
                        if e.check_shell_hit(other):
                            score += S.SCORE_SHELL_KILL

        self.enemies = [e for e in self.enemies if not e.dead]

        surviving = []
        for t in self.tiles:
            t.update(dt)
            if not (hasattr(t, 'dead') and t.dead):
                surviving.append(t)
        self.tiles = surviving

        for c in self.clouds[:]:
            c.update(dt)
            if c.world_x < camera_x - 200:
                c.world_x = camera_x + S.SCREEN_WIDTH + random.randint(0, 400)
                c.world_y = random.randint(40, S.SCREEN_HEIGHT // 3)

        if random.random() < dt * 0.3 and len(self.clouds) < 8:
            self.clouds.append(Cloud(
                camera_x + S.SCREEN_WIDTH + random.randint(50, 300),
                random.randint(40, S.SCREEN_HEIGHT // 3),
                self.sprites
            ))

        return score

    # ── Draw ──────────────────────────────────────────────────────────────────
    def draw(self, screen: pygame.Surface, camera_x: float):
        for c in self.clouds:
            c.draw(screen, camera_x)
        for t in self._visible_cache:
            t.draw(screen, camera_x)
        for e in self.enemies:
            e.draw(screen, camera_x)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def get_all_tiles(self) -> list:
        return self.tiles

    def get_nearby_tiles(self, world_x: float, margin: int = 3) -> list:
        pad = S.TILE_SIZE * margin
        left  = world_x - pad
        right = world_x + S.TILE_SIZE + pad
        return [t for t in self.tiles if left <= t.world_x <= right]

    def _visible_tiles(self, camera_x: float) -> list:
        left  = camera_x - S.TILE_SIZE
        right = camera_x + S.SCREEN_WIDTH + S.TILE_SIZE
        return [t for t in self.tiles if left <= t.world_x <= right]

    # ── Chunk spawner ─────────────────────────────────────────────────────────
    def _choose_chunk(self) -> dict:
        n = self._chunks_spawned
        if n < 6:
            return random.choice(NORMAL_CHUNKS)
        elif n < 12:
            pool = NORMAL_CHUNKS * 3 + GAP_CHUNKS
        elif n < 20:
            pool = NORMAL_CHUNKS * 2 + GAP_CHUNKS
        else:
            pool = NORMAL_CHUNKS + GAP_CHUNKS * 2
        return random.choice(pool)

    def _spawn_chunk(self):
        ts  = S.TILE_SIZE
        gy  = S.GROUND_Y
        ox  = self._chunk_right

        chunk_data = self._choose_chunk()
        chunk = chunk_data["cmds"]
        gaps  = chunk_data["gaps"]
        SAFE_START = 800

        for cmd in chunk:
            kind = cmd[0]

            if kind == "platform":
                _, rel_x, rel_y, count = cmd[0], cmd[1], cmd[2], cmd[3]
                py = gy + rel_y * ts
                for i in range(count):
                    wx = ox + rel_x * ts + i * ts
                    if wx > SAFE_START:
                        self.tiles.append(BrickTile(wx, py, self.sprites, self.particles))

            elif kind == "brick":
                wx = ox + cmd[1] * ts
                wy = gy + cmd[2] * ts
                if wx > SAFE_START:
                    self.tiles.append(BrickTile(wx, wy, self.sprites, self.particles))

            elif kind == "question":
                wx = ox + cmd[1] * ts
                wy = gy + cmd[2] * ts
                if wx > SAFE_START:
                    self.tiles.append(QuestionTile(wx, wy, self.sprites, self.particles))

            elif kind == "pipe":
                wx = ox + cmd[1] * ts
                h  = cmd[2]
                wy = gy - (h - 1) * ts
                if wx > SAFE_START:
                    self.tiles.append(PipeTile(wx, wy, h, self.sprites))

            elif kind == "goomba":
                ex = ox + cmd[1] * ts
                ey = gy - ts
                if ex > 1800:
                    self.enemies.append(Goomba(ex, ey, self.sprites))

            elif kind == "koopa":
                ex = ox + cmd[1] * ts
                ey = gy - ts * 2
                if ex > 1800:
                    self.enemies.append(Koopa(ex, ey, self.sprites, red=False))

            elif kind == "red_koopa":
                ex = ox + cmd[1] * ts
                ey = gy - ts * 2
                if ex > 1800:
                    self.enemies.append(Koopa(ex, ey, self.sprites, red=True))

        # Ground tiles — skip any tile index in a gap range
        for i in range(-2, CHUNK_WIDTH + 4):
            wx = ox + i * ts
            in_gap = (wx > SAFE_START) and any(s <= i < e for s, e in gaps)
            if not in_gap:
                self.tiles.append(GroundTile(wx, gy, self.sprites))

        self._chunks_spawned += 1
        self._chunk_right = ox + CHUNK_WIDTH * ts
