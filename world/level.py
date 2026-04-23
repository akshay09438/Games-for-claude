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

    # Chunk J — Staircase Up (5 rising steps)
    {"cmds": [
        ("platform",  1, -2, 3),
        ("platform",  5, -4, 3),
        ("platform",  9, -6, 3),
        ("platform", 14, -4, 3),
        ("platform", 20, -2, 3),
        ("goomba",   3, -2),
        ("koopa",    17),
    ], "gaps": []},

    # Chunk K — Coin Row (8 coins in a line)
    {"cmds": [
        ("coin",  4, -3), ("coin",  5, -3), ("coin",  6, -3),
        ("coin",  7, -3), ("coin",  8, -3), ("coin",  9, -3),
        ("coin", 10, -3), ("coin", 11, -3),
        ("goomba",  2, 0),
        ("goomba", 20, 0),
        ("koopa",  25),
    ], "gaps": []},

    # Chunk L — Pipe Gauntlet (4 pipes, piranhas in 2)
    {"cmds": [
        ("pipe",    3, 2), ("piranha", 3),
        ("pipe",    9, 3),
        ("pipe",   16, 2), ("piranha", 16),
        ("pipe",   22, 3),
        ("goomba",  6, 0),
        ("goomba", 12, 0),
    ], "gaps": []},

    # Chunk M — Platform Hop (6 small platforms)
    {"cmds": [
        ("platform",  1, -3, 2),
        ("platform",  5, -3, 2),
        ("platform",  9, -3, 2),
        ("platform", 13, -3, 2),
        ("platform", 17, -3, 2),
        ("platform", 22, -3, 2),
        ("coin",  2, -6), ("coin",  6, -6), ("coin", 10, -6),
        ("coin", 14, -6), ("coin", 18, -6), ("coin", 23, -6),
        ("goomba", 25, 0),
    ], "gaps": []},

    # Chunk N — Coin Block Heaven (9 question blocks 3×3)
    {"cmds": [
        ("question",  5, -4), ("question",  6, -4), ("question",  7, -4),
        ("question",  5, -7), ("question",  6, -7), ("question",  7, -7),
        ("question",  5,-10), ("question",  6,-10), ("question",  7,-10),
        ("goomba",    2,   0), ("goomba",   14,  0),
        ("red_koopa", 22),
    ], "gaps": []},

    # Chunk O — Castle Bricks (dense bricks, red koopas)
    {"cmds": [
        ("brick",  2, -4), ("brick",  3, -4), ("brick",  4, -4),
        ("brick",  8, -4), ("brick",  9, -4), ("brick", 10, -4),
        ("brick", 15, -4), ("brick", 16, -4), ("brick", 17, -4),
        ("brick",  2, -7), ("brick",  3, -7),
        ("brick", 14, -7), ("brick", 15, -7),
        ("red_koopa",  6),
        ("red_koopa", 19),
        ("goomba",    12, 0),
    ], "gaps": []},

    # Chunk P — Enemy Gauntlet (dense enemies, open field)
    {"cmds": [
        ("goomba",  2, 0), ("goomba",  5, 0), ("goomba",  8, 0),
        ("goomba", 11, 0), ("goomba", 14, 0),
        ("koopa",  18),
        ("red_koopa", 22),
        ("question",  6, -4),
        ("question", 12, -4),
    ], "gaps": []},

    # Chunk Q — Moving Platform bridge + coins
    {"cmds": [
        ("moving_platform",  4, -4, 3, "horizontal", 6),
        ("moving_platform", 18, -4, 3, "vertical",   3),
        ("coin",  5, -7), ("coin",  6, -7), ("coin",  7, -7),
        ("question",  13, -4),
        ("goomba",  2, 0),
        ("koopa",  24),
    ], "gaps": []},

    # Chunk R — Tall Pipe + Hidden Coin Above
    {"cmds": [
        ("pipe",    6, 4),
        ("pipe",   18, 3),
        ("coin",    7, -6), ("coin",  8, -6),
        ("question",14, -6),
        ("goomba",  2, 0),
        ("goomba", 12, 0),
        ("goomba", 22, 0),
    ], "gaps": []},

    # Chunk S — Piranha Row (3 pipes, staggered plant phases)
    {"cmds": [
        ("pipe",    4, 2), ("piranha",  4),
        ("pipe",   12, 2), ("piranha", 12),
        ("pipe",   20, 2), ("piranha", 20),
        ("goomba",  7, 0),
        ("goomba", 16, 0),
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

    # Double Gap — two 3-tile pits with a platform between
    {"cmds": [
        ("platform", 12, -3, 4),
        ("question", 13, -6),
        ("goomba",  2, 0),
        ("koopa",  24),
    ], "gaps": [(5, 8), (19, 22)]},

    # Moving Bridge — only way across is a moving platform
    {"cmds": [
        ("moving_platform", 10, -4, 4, "horizontal", 8),
        ("coin", 10, -7), ("coin", 11, -7), ("coin", 12, -7),
        ("question", 20, -4),
        ("goomba",  2, 0),
        ("red_koopa", 24),
    ], "gaps": [(8, 18)]},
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
        self.coins:   list = []
        self.items:   list = []
        self._moving_platforms: list = []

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
                    and getattr(e, '_was_moving', True)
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

        # Update moving platforms
        for mp in self._moving_platforms:
            mp.update(dt)
            if (not mario.dead
                    and mp.rect.left - 4 <= mario.rect.centerx <= mp.rect.right + 4
                    and abs(mario.rect.bottom - mp.rect.top) <= 6
                    and mario.on_ground):
                mario.world_x += mp.delta_x
                mario.world_y += mp.delta_y
                mario._update_rect()
        self._moving_platforms = [mp for mp in self._moving_platforms
                                  if mp.world_x > camera_x - S.SCREEN_WIDTH]

        # Update coins
        nearby_tiles = self._visible_tiles(camera_x)
        for c in self.coins[:]:
            c.update(dt, mario)
            if c.dead:
                self.coins.remove(c)
        self.coins = [c for c in self.coins if c.world_x > camera_x - S.SCREEN_WIDTH]

        # Update items (mushroom slides, fire flower waits)
        for item in self.items[:]:
            item.update(dt, mario, nearby_tiles)
            if item.dead:
                self.items.remove(item)
        self.items = [i for i in self.items if i.world_x > camera_x - S.SCREEN_WIDTH]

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
        for coin in self.coins:
            coin.draw(screen, camera_x)
        for item in self.items:
            item.draw(screen, camera_x)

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

    def _spawn_item(self, kind: str, wx: float, wy: float):
        from entities.item import Mushroom, FireFlower
        if kind == "mushroom":
            self.items.append(Mushroom(wx, wy, self.sprites))
        elif kind == "fire_flower":
            self.items.append(FireFlower(wx, wy, self.sprites))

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
                import random as _rnd
                wx = ox + cmd[1] * ts
                wy = gy + cmd[2] * ts
                if wx > SAFE_START:
                    contents = cmd[3] if len(cmd) > 3 else (
                        _rnd.choices(
                            ["coin", "mushroom", "fire_flower"],
                            weights=[70, 20, 10]
                        )[0]
                    )
                    self.tiles.append(
                        QuestionTile(wx, wy, self.sprites, self.particles,
                                     contents=contents,
                                     on_spawn=self._spawn_item)
                    )

            elif kind == "coin":
                cx = ox + cmd[1] * ts
                cy = gy + cmd[2] * ts
                if cx > SAFE_START:
                    from entities.coin import Coin
                    self.coins.append(Coin(cx, cy, self.sprites))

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

            elif kind == "piranha":
                ex = ox + cmd[1] * ts
                pipe_top_y = gy - ts   # 2-tile pipe, top at GROUND_Y - ts
                if ex > 1800:
                    from entities.piranha import Piranha
                    self.enemies.append(Piranha(ex, pipe_top_y, self.sprites))

            elif kind == "moving_platform":
                # cmd = ("moving_platform", rel_x, rel_y, width_tiles, mode, travel_tiles)
                wx   = ox + cmd[1] * ts
                wy   = gy + cmd[2] * ts
                wt   = cmd[3]
                mode = cmd[4]
                trvl = cmd[5]
                if wx > SAFE_START:
                    from world.platform import MovingPlatform
                    mp = MovingPlatform(wx, wy, wt, mode, trvl, self.sprites)
                    self.tiles.append(mp)
                    self._moving_platforms.append(mp)

        # Ground tiles — skip any tile index in a gap range
        for i in range(-2, CHUNK_WIDTH + 4):
            wx = ox + i * ts
            in_gap = (wx > SAFE_START) and any(s <= i < e for s, e in gaps)
            if not in_gap:
                self.tiles.append(GroundTile(wx, gy, self.sprites))

        self._chunks_spawned += 1
        self._chunk_right = ox + CHUNK_WIDTH * ts
