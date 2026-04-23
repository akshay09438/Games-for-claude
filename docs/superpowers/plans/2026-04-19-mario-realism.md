# Mario Realism Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the desktop-overlay Mario feel like authentic NES Super Mario Bros — ground pits, collectible coins, classic HUD, sound effects, lives, proper power-ups, and enemy edge-awareness.

**Architecture:** Eight independent but layered tasks. Tasks 1–3 are foundational (change physics, entities, HUD). Tasks 4–8 build on top and can be done in any order after 1–3.

**Tech Stack:** Python 3.11, pygame-ce 2.5.7, Win32 ctypes overlay — no new external deps. Sounds generated programmatically via `array` + `pygame.mixer`. All code vanilla Python.

---

## File Map

| File | What changes |
|------|-------------|
| `systems/physics.py` | Remove unconditional ground clamp (Task 1) |
| `world/tile.py` | `GroundTile.solid = True`; `QuestionTile` emits pending spawn (Task 1, 6) |
| `world/level.py` | Gap support, coin/powerup lists, edge-tile queries (Tasks 1–2, 6–8) |
| `entities/mario.py` | Gap lookahead auto-jump, pit death check (Task 1) |
| `entities/coin.py` | **NEW** — collectible coin entity (Task 2) |
| `ui/hud.py` | Full rewrite — classic Mario HUD (Task 3) |
| `systems/audio.py` | **NEW** — programmatic sound generation (Task 4) |
| `entities/powerup.py` | **NEW** — mushroom / fire-flower item (Task 6) |
| `entities/goomba.py` | Edge-turn logic (Task 7) |
| `entities/koopa.py` | Edge-turn logic (Task 7) |
| `game.py` | Lives, timer, game-over state, audio init, coins counter (Tasks 3–5) |
| `settings.py` | `LIVES`, `LEVEL_TIME`, `PIT_DEATH_Y` (Tasks 1, 3, 5) |

---

## Task 1 — Ground Pits & Pit Death

Make gaps in the ground that kill Mario when he falls in. Requires:
(a) making `GroundTile` physically solid so removing them creates real gaps,
(b) removing the unconditional physics floor clamp,
(c) adding gap commands to chunks,
(d) adding a gap-edge auto-jump so the auto-runner can survive gaps,
(e) killing Mario when he falls off screen.

**Files:**
- Modify: `world/tile.py` (line 93)
- Modify: `systems/physics.py` (lines 56–63)
- Modify: `world/level.py` (ground spawner + 2 new gap chunks)
- Modify: `entities/mario.py` (`update` method — gap lookahead)
- Modify: `game.py` (pit death check in `_update`)
- Modify: `settings.py` (add `PIT_DEATH_Y`)

---

- [ ] **Step 1.1 — Make GroundTile solid**

In `world/tile.py`, change line 94:

```python
class GroundTile(Tile):
    solid = True   # was False — floor collision now via tile rect, not physics clamp
    def __init__(self, wx, wy, sprites):
        super().__init__(wx, wy, "ground", sprites)
```

- [ ] **Step 1.2 — Remove unconditional ground clamp from physics**

In `systems/physics.py`, delete the "Ground clamp" block (lines 57–63). The file should end after `entity.world_y = float(entity.rect.y)` on the Y-axis section:

```python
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
                if hasattr(tile, 'on_hit_from_below'):
                    tile.on_hit_from_below(entity)
    entity.world_y = float(entity.rect.y)
    # ← no ground clamp here — GroundTile is now solid, gaps are real
```

- [ ] **Step 1.3 — Add PIT_DEATH_Y to settings**

In `settings.py`, after the `GROUND_Y` line:

```python
PIT_DEATH_Y = SCREEN_HEIGHT + 200   # Mario dies if he falls this far below screen
```

- [ ] **Step 1.4 — Add gap support to level spawner**

In `world/level.py`, replace the ground-tile loop at the bottom of `_spawn_chunk` and add gap parsing:

```python
def _spawn_chunk(self):
    ts  = S.TILE_SIZE
    gy  = S.GROUND_Y
    ox  = self._chunk_right
    SAFE_START = 800

    chunk = random.choice(CHUNKS)

    # Collect gap ranges (in relative tile columns) from this chunk
    gap_cols: set[int] = set()

    for cmd in chunk:
        kind = cmd[0]

        if kind == "gap":
            _, gap_start, gap_w = cmd
            for col in range(gap_start, gap_start + gap_w):
                gap_cols.add(col)
            continue   # gaps have no other spawn logic

        rx = cmd[1] * ts

        if kind == "platform":
            _, rel_x, rel_y, count = cmd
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

        elif kind == "coin":
            from entities.coin import Coin
            wx = ox + cmd[1] * ts
            wy = gy + cmd[2] * ts
            self.coins.append(Coin(wx, wy, self.sprites))

    # Ground tiles — skip gap columns
    for i in range(-2, CHUNK_WIDTH + 4):
        if i in gap_cols:
            continue
        # Also add a second ground row below for visual fill
        wx = ox + i * ts
        self.tiles.append(GroundTile(wx, gy, self.sprites))
        self.tiles.append(GroundTile(wx, gy + ts, self.sprites))  # visual lower row

    self._chunk_right = ox + CHUNK_WIDTH * ts
```

Also add `self.coins: list = []` in `Level.__init__` and add these two gap chunks to `CHUNKS`:

```python
    # Chunk J — gap crossing (3-tile gap, platforms on each side)
    [
        ("platform",  1, -1, 4),
        ("gap",        6, 3),
        ("platform", 10, -1, 4),
        ("coin",       3, -3),
        ("coin",       4, -3),
        ("coin",      10, -3),
        ("goomba",    14,  0),
    ],
    # Chunk K — staircase ascent
    [
        ("platform",  1, -1, 3),
        ("platform",  5, -2, 3),
        ("platform",  9, -3, 3),
        ("platform", 13, -4, 3),
        ("coin",  2, -3),
        ("coin",  6, -4),
        ("coin", 10, -5),
        ("coin", 14, -6),
    ],
```

- [ ] **Step 1.5 — Add coin list to Level.update and Level.draw**

In `Level.update`, add after the tile-update block:

```python
        # Coins
        coin_pts = 0
        coin_count = 0
        for c in self.coins[:]:
            pts, cnt = c.update(dt, mario)
            coin_pts += pts
            coin_count += cnt
            if c.dead:
                self.coins.remove(c)
        score += coin_pts
        self._last_coin_count = coin_count   # picked up this frame
```

In `Level.__init__` add `self._last_coin_count = 0`.

In `Level.draw`, add:

```python
        for c in self.coins:
            c.draw(screen, camera_x)
```

Change `Level.update` signature to return `(score, coin_count)`:

```python
    def update(self, dt: float, mario, camera_x: float) -> tuple[int, int]:
        ...
        return score, self._last_coin_count
```

Update `game.py` caller:

```python
        enemy_points, coins_gained = self.level.update(dt, self.mario, self.camera.x)
        self.score += enemy_points
        self.coins += coins_gained
```

And add `self.coins = 0` in `Game.__init__`.

- [ ] **Step 1.6 — Gap-edge lookahead auto-jump in Mario**

In `entities/mario.py`, in the `update` method, add a gap lookahead after the existing wall auto-jump block (after line 123):

```python
        # Gap lookahead: if ground disappears 2 tiles ahead, jump now
        if (self.on_ground and not self._jump_held
                and self.vel_x > 30):
            look_x = self.world_x + self.rect.width + S.TILE_SIZE * 2
            look_y = self.world_y + self.rect.height + 4
            has_ground_ahead = any(
                t.solid and t.rect.left <= look_x <= t.rect.right
                and t.rect.top >= self.world_y + self.rect.height - 4
                for t in tiles
            )
            if not has_ground_ahead:
                self.vel_y = S.JUMP_VELOCITY
                self._jump_held      = True
                self._auto_jump_hold = True
                self._jump_held_timer = 0.0
                self.on_ground       = False
```

- [ ] **Step 1.7 — Pit death in game.py**

In `game.py`, in `_update`, after the Mario update call:

```python
        # Pit death
        if not self.mario.dead and self.mario.world_y > S.PIT_DEATH_Y:
            self.mario.dead = True
            self.mario.vel_y = 0
```

- [ ] **Step 1.8 — Smoke test: run game, walk into a gap, confirm Mario falls and dies**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: Mario falls into gaps and dies. Ground remains solid where tiles exist.

---

## Task 2 — Collectible World Coins

Coins float in the level at chunk-defined positions. Collecting them plays a particle and increments a coin counter (shown in HUD, Task 3).

**Files:**
- Create: `entities/coin.py`
- (Level integration already done in Task 1 Step 1.4–1.5)

---

- [ ] **Step 2.1 — Create entities/coin.py**

```python
"""entities/coin.py — Collectible world coin."""
import pygame
import settings as S


class Coin:
    def __init__(self, world_x: float, world_y: float, sprites: dict):
        self.world_x = float(world_x)
        self.world_y = float(world_y)
        self.sprites  = sprites
        self.dead     = False
        self._anim_timer = 0.0
        self._anim_frame = 0   # 0–3 for spin illusion (width oscillation)
        ts = S.TILE_SIZE
        # Hitbox: centred, slightly smaller than tile
        self.rect = pygame.Rect(
            int(world_x) + ts // 4,
            int(world_y) + ts // 8,
            ts // 2,
            ts * 3 // 4,
        )

    def update(self, dt: float, mario) -> tuple[int, int]:
        """Returns (score_pts, coin_count). Both 0 unless collected this frame."""
        if self.dead:
            return 0, 0

        self._anim_timer += dt
        if self._anim_timer >= 0.12:
            self._anim_timer = 0.0
            self._anim_frame = (self._anim_frame + 1) % 4

        if mario.rect.colliderect(self.rect):
            self.dead = True
            return S.SCORE_COIN, 1

        return 0, 0

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -S.TILE_SIZE or sx > S.SCREEN_WIDTH + S.TILE_SIZE:
            return

        surf = self.sprites.get("coin")
        if surf is None:
            return

        # Spin illusion: scale width by abs(sin(frame))
        import math
        scale_factors = [1.0, 0.6, 0.1, 0.6]
        w_scale = scale_factors[self._anim_frame]
        coin_w = surf.get_width()
        coin_h = surf.get_height()
        visible_w = max(2, int(coin_w * w_scale))
        stretched = pygame.transform.scale(surf, (visible_w, coin_h))
        offset_x = (coin_w - visible_w) // 2
        # Centre coin in tile
        cx = sx + (S.TILE_SIZE - coin_w) // 2 + offset_x
        cy = sy + (S.TILE_SIZE - coin_h) // 2
        screen.blit(stretched, (cx, cy))
```

- [ ] **Step 2.2 — Add coin rows to existing CHUNKS in level.py**

Add `("coin", ...)` entries to chunks A–I that currently have none. Coins float 2–3 tiles above ground, in groups of 3–5, above open stretches:

```python
    # Chunk A — add coin row above the goombas
    [
        ("question",  4, -4),
        ("question",  5, -4),
        ("question",  6, -4),
        ("brick",     8, -4),
        ("brick",     9, -4),
        ("coin",     14, -2),
        ("coin",     15, -2),
        ("coin",     16, -2),
        ("goomba",   12, 0),
        ("goomba",   20, 0),
    ],
    # Chunk C — coins between pipes
    [
        ("pipe",      4, 2),
        ("pipe",     14, 2),
        ("question",  9, -4),
        ("question", 10, -4),
        ("coin",      6, -2),
        ("coin",      7, -2),
        ("coin",      8, -2),
        ("goomba",    2,  0),
        ("koopa",    20),
    ],
    # Chunk F — open run enemies only, add coin arc
    [
        ("coin",  6, -2),
        ("coin",  7, -3),
        ("coin",  8, -4),
        ("coin",  9, -3),
        ("coin", 10, -2),
        ("goomba",  3,  0),
        ("goomba",  8,  0),
        ("goomba", 13,  0),
        ("goomba", 18,  0),
        ("koopa",  24),
    ],
```

- [ ] **Step 2.3 — Smoke test: coins visible and collectible**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: spinning coins appear in the level; running Mario into them makes them disappear.

---

## Task 3 — Classic Mario HUD

Replace the single-line text strip with the authentic NES layout: player name + score on left, coin count centre-left, world name centre-right, countdown timer right, and lives under the name. Draws a faint dark banner so it's readable over the transparent desktop.

**Files:**
- Modify: `ui/hud.py` (full rewrite)
- Modify: `settings.py` (add `LIVES = 3`, `LEVEL_TIME = 400`)
- Modify: `game.py` (pass coins/lives/time_left to HUD; add timer logic)

---

- [ ] **Step 3.1 — Add constants to settings.py**

```python
LIVES      = 3     # starting lives
LEVEL_TIME = 400   # seconds countdown per world
```

- [ ] **Step 3.2 — Add timer + lives to game.py**

In `Game.__init__`:

```python
        self.lives     = S.LIVES
        self.coins     = 0         # already added in Task 1
        self.time_left = float(S.LEVEL_TIME)
        self._game_over = False
```

In `Game._update`, add timer countdown (only when Mario is alive):

```python
        if not self.mario.dead and not self._game_over:
            self.time_left = max(0.0, self.time_left - dt)
            if self.time_left <= 0:
                self.mario.dead = True   # time's up
```

Update the `self.hud.draw(...)` call in `_draw` to pass new args (see Step 3.3).

- [ ] **Step 3.3 — Rewrite ui/hud.py**

Replace entire file:

```python
"""ui/hud.py — Classic NES-style Mario HUD."""
import pygame
import settings as S


_BANNER_H = 52   # pixel height of HUD banner


class HUD:
    def __init__(self):
        self._font_lg = None
        self._font_sm = None
        self._banner  = None   # pre-rendered dark strip
        self._banner_w = 0
        # Score rolls up smoothly
        self._displayed_score = 0

    # ── Fonts ─────────────────────────────────────────────────────────────────
    def _lg(self):
        if self._font_lg is None:
            try:
                self._font_lg = pygame.font.SysFont("Courier New", 20, bold=True)
            except Exception:
                self._font_lg = pygame.font.Font(None, 22)
        return self._font_lg

    def _sm(self):
        if self._font_sm is None:
            try:
                self._font_sm = pygame.font.SysFont("Courier New", 14, bold=True)
            except Exception:
                self._font_sm = pygame.font.Font(None, 15)
        return self._font_sm

    # ── Banner ─────────────────────────────────────────────────────────────────
    def _get_banner(self, w: int) -> pygame.Surface:
        if self._banner is None or self._banner_w != w:
            self._banner_w = w
            s = pygame.Surface((w, _BANNER_H), pygame.SRCALPHA)
            s.fill((0, 0, 0, 160))   # semi-transparent black
            self._banner = s
        return self._banner

    # ── Update ─────────────────────────────────────────────────────────────────
    def update(self, dt: float, score: int):
        diff = score - self._displayed_score
        if diff > 0:
            self._displayed_score = min(
                self._displayed_score + max(1, int(diff * 8 * dt)), score
            )

    # ── Draw ───────────────────────────────────────────────────────────────────
    def draw(self, screen: pygame.Surface, score: int,
             coins: int, lives: int, time_left: float,
             world: str = "1-1", game_over: bool = False):

        w = screen.get_width()
        screen.blit(self._get_banner(w), (0, 0))

        font  = self._lg()
        small = self._sm()
        WHITE = (255, 255, 255)
        YELLOW = (255, 220, 0)

        def _txt(text, x, y, col=WHITE, f=None):
            f = f or font
            surf = f.render(text, True, col)
            screen.blit(surf, (x, y))

        # Column positions
        col1 = 20
        col2 = w // 4
        col3 = w // 2
        col4 = w * 3 // 4

        # Row 1 — labels
        _txt("MARIO",    col1,  6, col=WHITE, f=small)
        _txt("\u00a4\u00a4",    col2,  6, col=YELLOW, f=small)   # coin icon label
        _txt("WORLD",    col3,  6, col=WHITE, f=small)
        _txt("TIME",     col4,  6, col=WHITE, f=small)

        # Row 2 — values
        _txt(f"{self._displayed_score:06d}", col1, 24)
        _txt(f"x{coins:02d}",                col2, 24, col=YELLOW)
        _txt(world,                          col3, 24)
        _txt(f"{int(time_left):03d}",        col4, 24,
             col=(255, 80, 80) if time_left < 100 else WHITE)

        # Lives (bottom-left of banner)
        _txt(f"\u2665 x{lives}", col1 + 130, 6, col=(255, 100, 100), f=small)

        # Game over overlay
        if game_over:
            self._draw_game_over(screen)

    def _draw_game_over(self, screen: pygame.Surface):
        w, h = screen.get_width(), screen.get_height()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        font = self._lg()
        go = font.render("GAME OVER", True, (255, 255, 255))
        rs = font.render("Press SPACE to restart", True, (200, 200, 200))
        screen.blit(go, (w // 2 - go.get_width() // 2, h // 2 - 30))
        screen.blit(rs, (w // 2 - rs.get_width() // 2, h // 2 + 10))
```

- [ ] **Step 3.4 — Update game.py draw call**

In `Game._draw`, change the HUD call:

```python
        self.hud.draw(
            self.screen, self.score,
            coins=self.coins,
            lives=self.lives,
            time_left=self.time_left,
            world="1-1",
            game_over=self._game_over,
        )
```

- [ ] **Step 3.5 — Smoke test: HUD visible**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: dark banner at top with MARIO / score / coins / WORLD / TIME. Timer counts down. Coin collects increment counter.

---

## Task 4 — Sound Effects

Generate all sounds programmatically via `array` + `pygame.mixer` — no audio files needed. Sounds: jump, coin, stomp, death, brick-break, power-up.

**Files:**
- Create: `systems/audio.py`
- Modify: `entities/mario.py` (jump, death)
- Modify: `entities/goomba.py` (stomp)
- Modify: `world/tile.py` (coin/brick)
- Modify: `game.py` (init audio)

---

- [ ] **Step 4.1 — Create systems/audio.py**

```python
"""systems/audio.py — Programmatic sound effects via pygame.mixer."""
import array
import math
import pygame

_RATE  = 22050
_inst  = None


def init():
    global _inst
    _inst = _AudioSystem()


def play(name: str):
    if _inst:
        _inst.play(name)


class _AudioSystem:
    def __init__(self):
        try:
            pygame.mixer.init(frequency=_RATE, size=-16, channels=1, buffer=512)
            self._ok = True
        except Exception:
            self._ok = False
            return

        self._sounds = {
            "jump":    self._tone(520, 0.10, vol=0.28),
            "coin":    self._multi([1047, 1319], [0.07, 0.10], vol=0.22),
            "stomp":   self._tone(180, 0.08, vol=0.30, wave="square"),
            "death":   self._descend([660, 330, 165], 0.20, vol=0.30),
            "brick":   self._tone(280, 0.07, vol=0.25, wave="square"),
            "powerup": self._ascend([330, 392, 494, 523, 659], 0.08, vol=0.28),
        }

    def play(self, name: str):
        if not self._ok:
            return
        s = self._sounds.get(name)
        if s:
            s.play()

    # ── Generators ─────────────────────────────────────────────────────────────
    @staticmethod
    def _tone(freq, dur, vol=0.3, wave="sine"):
        n = int(_RATE * dur)
        buf = array.array('h')
        for i in range(n):
            t     = i / _RATE
            fade  = max(0.0, 1.0 - i / n)
            if wave == "square":
                raw = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
            else:
                raw = math.sin(2 * math.pi * freq * t)
            buf.append(int(32767 * vol * fade * raw))
        return pygame.mixer.Sound(buffer=buf)

    @staticmethod
    def _multi(freqs, durs, vol=0.3):
        """Play a sequence of tones concatenated."""
        buf = array.array('h')
        for freq, dur in zip(freqs, durs):
            n = int(_RATE * dur)
            for i in range(n):
                t    = i / _RATE
                fade = max(0.0, 1.0 - i / n)
                buf.append(int(32767 * vol * fade * math.sin(2 * math.pi * freq * t)))
        return pygame.mixer.Sound(buffer=buf)

    @staticmethod
    def _descend(freqs, dur_each, vol=0.3):
        buf = array.array('h')
        n = int(_RATE * dur_each)
        for freq in freqs:
            for i in range(n):
                t    = i / _RATE
                fade = max(0.0, 1.0 - i / n)
                buf.append(int(32767 * vol * fade * math.sin(2 * math.pi * freq * t)))
        return pygame.mixer.Sound(buffer=buf)

    @staticmethod
    def _ascend(freqs, dur_each, vol=0.3):
        buf = array.array('h')
        n = int(_RATE * dur_each)
        for freq in freqs:
            for i in range(n):
                t    = i / _RATE
                fade = max(0.0, 1.0 - i / n)
                buf.append(int(32767 * vol * fade * math.sin(2 * math.pi * freq * t)))
        return pygame.mixer.Sound(buffer=buf)
```

- [ ] **Step 4.2 — Init audio in game.py**

In `game.py`, after imports:

```python
from systems import audio
```

In `Game.__init__`, before anything else:

```python
        audio.init()
```

- [ ] **Step 4.3 — Jump sound in mario.py**

In `entities/mario.py`, add import at top:

```python
from systems import audio
```

In `_input`, in the jump-initiation block (after `self.on_ground = False`):

```python
        if jump and self.on_ground and not self._jump_held:
            self.vel_y = S.JUMP_VELOCITY
            self._jump_held = True
            self._jump_held_timer = 0.0
            self.on_ground = False
            audio.play("jump")
```

In `take_damage`, at the top of the `else` branch (when Mario dies):

```python
        else:
            self.dead = True
            self.vel_y = -400
            self._dead_timer = 0.0
            audio.play("death")
```

- [ ] **Step 4.4 — Stomp sound in goomba.py**

In `entities/goomba.py`, add import:

```python
from systems import audio
```

In `_squish` method, add:

```python
    def _squish(self):
        self._squished = True
        self._squish_timer = 0.5
        self.vel_x = 0
        self.vel_y = 0
        self.rect.height = S.TILE_SIZE // 2
        audio.play("stomp")
```

- [ ] **Step 4.5 — Brick/coin sounds in tile.py**

In `world/tile.py`, add import at top:

```python
from systems import audio
```

In `BrickTile.on_hit_from_below`, after `self.dead = True`:

```python
            self.dead = True
            audio.play("brick")
            if self.particles: ...
```

In `QuestionTile.on_hit_from_below`, after `self.hit = True`:

```python
            self.hit = True
            audio.play("coin")
            ...
```

- [ ] **Step 4.6 — Smoke test: sounds play on actions**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: audible beep on jump, coin ding on question block hit, thud on stomp, descending tone on death.

---

## Task 5 — Lives System & Game Over

Mario starts with 3 lives. Each death costs a life. At 0 lives: game over screen (already drawn by HUD in Task 3). SPACE restarts.

**Files:**
- Modify: `game.py` (lives tracking, respawn logic, game-over restart)

---

- [ ] **Step 5.1 — Lives-aware respawn in game.py**

Replace the respawn block in `_update`:

```python
        # Respawn / lives
        if self.mario.dead:
            self._respawn_timer += dt
            if self._respawn_timer >= self._respawn_delay:
                self._respawn_timer = 0.0
                if self.lives > 1:
                    self.lives -= 1
                    respawn_x = self.camera.x + S.SCREEN_WIDTH * 0.35
                    self.mario.respawn(respawn_x, self._spawn_y)
                    self.time_left = float(S.LEVEL_TIME)   # reset timer on new life
                else:
                    self._game_over = True
```

- [ ] **Step 5.2 — Restart on SPACE during game over**

In `_handle_events`, add:

```python
        if self._game_over and window_manager.get_key_state(0x20):  # SPACE
            self._restart()
```

Add `_restart` method to `Game`:

```python
    def _restart(self):
        """Full reset for new game."""
        self.score       = 0
        self.coins       = 0
        self.lives       = S.LIVES
        self.time_left   = float(S.LEVEL_TIME)
        self._game_over  = False
        # Re-build level
        self.level = Level(self.sprites, self.particles)
        self.level.generate_initial(S.SCREEN_WIDTH)
        respawn_x = S.SCREEN_WIDTH * 0.35
        self.mario.respawn(respawn_x, self._spawn_y)
```

- [ ] **Step 5.3 — Smoke test: lose lives, see game over, restart**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: each death decrements the lives counter in HUD. At 0 lives, GAME OVER overlay appears. SPACE restarts cleanly.

---

## Task 6 — Power-up Entities

When Mario hits a Question block, a physical mushroom (or fire flower) pops out, bounces, slides along the ground, and can be collected. If Mario is small → mushroom; if already big → fire flower.

**Files:**
- Create: `entities/powerup.py`
- Modify: `world/tile.py` (`QuestionTile.on_hit_from_below` emits `pending_spawn`)
- Modify: `world/level.py` (`self.powerups` list, update/draw/collect)
- Modify: `game.py` (power-up sound)

---

- [ ] **Step 6.1 — Create entities/powerup.py**

```python
"""entities/powerup.py — Mushroom / Fire Flower that pops from Question blocks."""
import pygame
import settings as S
from systems.physics import resolve_tile_collisions
from systems import audio


class Powerup:
    MUSHROOM = "mushroom"
    FLOWER   = "fire_flower"

    def __init__(self, world_x: float, world_y: float, kind: str, sprites: dict):
        self.world_x  = float(world_x)
        self.world_y  = float(world_y)
        self.kind     = kind
        self.sprites  = sprites
        self.dead     = False
        self.vel_x    = 80.0    # slides right after appearing
        self.vel_y    = -60.0   # initial pop-up
        self.on_ground = False
        # Emerge animation: rises out of block over 0.3s
        self._emerge_y   = float(world_y)
        self._emerge_done = False
        self._emerge_timer = 0.0
        ts = S.TILE_SIZE
        self.rect = pygame.Rect(int(world_x), int(world_y), ts, ts)

    def update(self, dt: float, tiles: list, mario) -> bool:
        """Returns True if collected this frame."""
        if self.dead:
            return False

        # Emerge: rise 1 tile over 0.25s before full physics
        if not self._emerge_done:
            self._emerge_timer += dt
            self.world_y -= S.TILE_SIZE * dt / 0.25
            self.rect.y = int(self.world_y)
            if self._emerge_timer >= 0.25:
                self._emerge_done = True
            return False

        # Physics
        self.vel_y = min(self.vel_y + S.GRAVITY * dt, 600)
        self.world_x += self.vel_x * dt
        self.world_y += self.vel_y * dt
        self.rect.x = int(self.world_x)
        self.rect.y = int(self.world_y)
        resolve_tile_collisions(self, tiles)
        self.world_x = float(self.rect.x)
        self.world_y = float(self.rect.y)

        # Reverse at walls (vel_x zeroed by X collision)
        if self.vel_x == 0:
            self.vel_x = -80.0 if self._prev_vel_x > 0 else 80.0
        self._prev_vel_x = self.vel_x

        # Collect
        if mario.rect.colliderect(self.rect):
            self._apply(mario)
            self.dead = True
            audio.play("powerup")
            return True

        return False

    def _apply(self, mario):
        from entities.mario import SMALL, BIG, FIRE
        if self.kind == self.MUSHROOM:
            if mario.form == SMALL:
                mario.grow()
        elif self.kind == self.FLOWER:
            mario.form = FIRE
            mario._update_rect()

    def draw(self, screen: pygame.Surface, camera_x: float):
        if self.dead:
            return
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx < -S.TILE_SIZE or sx > S.SCREEN_WIDTH + S.TILE_SIZE:
            return
        surf = self.sprites.get(self.kind)
        if surf:
            screen.blit(surf, (sx, sy))
```

Add `self._prev_vel_x = 80.0` to `__init__` (already implied — add explicitly after `self.vel_x = 80.0`).

- [ ] **Step 6.2 — QuestionTile emits pending_spawn instead of calling grow() directly**

In `world/tile.py`, replace `QuestionTile.on_hit_from_below`:

```python
    def on_hit_from_below(self, entity):
        from entities.mario import Mario, SMALL
        if self.hit or not isinstance(entity, Mario):
            return
        self.hit  = True
        self.kind = "question_hit"
        entity.add_score(S.SCORE_QUESTION_HIT)
        if self.particles:
            self.particles.add_coin_popup(
                self.world_x + S.TILE_SIZE // 2,
                self.world_y - S.TILE_SIZE
            )
        # Choose what pops out
        if entity.form == SMALL:
            spawn_kind = "mushroom"
        else:
            spawn_kind = "fire_flower"
        self.pending_spawn = {
            "kind": spawn_kind,
            "wx":   self.world_x,
            "wy":   self.world_y - S.TILE_SIZE,
        }
```

Add `self.pending_spawn = None` to `QuestionTile.__init__`.

- [ ] **Step 6.3 — Level manages powerup list**

In `world/level.py`, in `Level.__init__`:

```python
        self.powerups: list = []
```

In `Level.update`, after the tile-update block (surviving):

```python
        # Collect pending powerup spawns from question tiles
        from entities.powerup import Powerup
        for t in self.tiles:
            if getattr(t, 'pending_spawn', None):
                p = t.pending_spawn
                t.pending_spawn = None
                self.powerups.append(
                    Powerup(p['wx'], p['wy'], p['kind'], self.sprites)
                )

        # Update powerups
        for pu in self.powerups[:]:
            pu.update(dt, visible_tiles, mario)
            if pu.dead:
                self.powerups.remove(pu)
```

In `Level.draw`:

```python
        for pu in self.powerups:
            pu.draw(screen, camera_x)
```

- [ ] **Step 6.4 — Smoke test: hit a question block, mushroom pops out**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: hitting a question block from below makes a mushroom pop out and slide along the ground. Collecting it grows Small Mario or grants fire form.

---

## Task 7 — Enemy Edge Detection

Goombas and Koopas turn around at platform edges instead of walking into thin air. They check one tile ahead for ground support.

**Files:**
- Modify: `entities/goomba.py`
- Modify: `entities/koopa.py`

---

- [ ] **Step 7.1 — Edge detection helper in goomba.py**

In `entities/goomba.py`, add a helper and call it in `update`:

```python
    def _ground_ahead(self, tiles: list) -> bool:
        """Return True if there is ground 1 tile ahead in the current direction."""
        step     = self.rect.width if self.vel_x > 0 else -1
        check_x  = self.world_x + step
        check_y  = self.world_y + self.rect.height + 4   # just below feet
        # Check tiles
        for t in tiles:
            if t.solid and t.rect.left <= check_x <= t.rect.right:
                if abs(t.rect.top - (self.world_y + self.rect.height)) < S.TILE_SIZE:
                    return True
        # Check natural ground level
        return check_y >= S.GROUND_Y
```

In `update`, before the position update lines:

```python
        if self.on_ground and not self._squished:
            if not self._ground_ahead(tiles):
                self.vel_x = -self.vel_x
                self.facing = 1 if self.vel_x > 0 else -1
```

- [ ] **Step 7.2 — Edge detection helper in koopa.py**

Open `entities/koopa.py` and add the same helper (verbatim from Step 7.1) and call it the same way in Koopa's `update` method, but only when the Koopa is in WALK state (not shell/slide):

```python
        # Only turn at edges when walking (not in shell mode)
        if self.state == Koopa.WALK and self.on_ground:
            if not self._ground_ahead(tiles):
                self.vel_x = -self.vel_x
                self.facing = 1 if self.vel_x > 0 else -1
```

- [ ] **Step 7.3 — Smoke test: enemies stay on platforms**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: Goombas and Koopas on elevated platforms walk back and forth instead of falling off edges.

---

## Task 8 — Additional Chunk Variety

Add a staircase-descent chunk, a tight-pipe gauntlet chunk, and a zigzag-gap chunk to expand level variety. Also ensure existing chunks reference coin commands (already done in Task 2).

**Files:**
- Modify: `world/level.py` (add chunks L, M, N)

---

- [ ] **Step 8.1 — Add 3 new chunks to CHUNKS list in level.py**

Append to the `CHUNKS` list:

```python
    # Chunk L — descending staircase (mirror of K)
    [
        ("platform", 13, -4, 3),
        ("platform",  9, -3, 3),
        ("platform",  5, -2, 3),
        ("platform",  1, -1, 3),
        ("coin", 14, -6),
        ("coin", 10, -5),
        ("coin",  6, -4),
        ("coin",  2, -3),
        ("goomba", 20, 0),
    ],
    # Chunk M — pipe gauntlet (3 pipes of varying heights)
    [
        ("pipe",  3, 2),
        ("pipe",  9, 3),
        ("pipe", 16, 2),
        ("coin",  6, -2),
        ("coin",  7, -2),
        ("coin", 12, -3),
        ("coin", 13, -3),
        ("goomba", 20, 0),
        ("koopa",  24),
    ],
    # Chunk N — double gap with island
    [
        ("gap",  4, 3),
        ("platform", 8, -1, 4),
        ("gap", 13, 3),
        ("coin",  8, -3),
        ("coin",  9, -3),
        ("coin", 10, -3),
        ("coin", 11, -3),
        ("question", 9, -5),
    ],
```

- [ ] **Step 8.2 — Smoke test: play through and verify new chunks appear**

```bash
cd C:/Users/Akshay/desktop-mario && python main.py
```

Expected: staircase up/down chunks, 3-pipe gauntlet, and double-gap island appear in rotation.

---

## Self-Review Checklist

- [x] Ground gaps: Task 1 makes GroundTile solid, removes clamp, adds gap commands, pit death ✓
- [x] Collectible coins: Task 2 creates Coin entity + chunk commands ✓  
- [x] Classic HUD: Task 3 full rewrite with score/coins/world/time/lives ✓
- [x] Sound: Task 4 creates audio.py with programmatic tones, wired into all actions ✓
- [x] Lives + game over: Task 5 lives decrement, game-over state, restart ✓
- [x] Power-ups: Task 6 physical items pop from blocks, collectible ✓
- [x] Enemy edges: Task 7 Goomba + Koopa won't walk off platforms ✓
- [x] Chunk variety: Task 8 adds 3 new chunk types ✓
- [x] `Level.update` signature changed to `tuple[int,int]` — updated all callers in Task 1 Step 1.5 ✓
- [x] `pending_spawn` added to `QuestionTile.__init__` in Task 6 Step 6.2 ✓
- [x] `audio.play("powerup")` is in audio.py under key "powerup" ✓
- [x] `Powerup._prev_vel_x` initialised before first use ✓
- [x] `self.coins` added to `Game.__init__` in Task 1 Step 1.5 ✓
- [x] Coin level cull: `self.coins = [c for c in self.coins if c.world_x > cull_x]` — **ADD** to the cull block in `Level.update` (alongside tiles/enemies)
- [x] Powerup level cull: `self.powerups = [p for p in self.powerups if p.world_x > cull_x]` — **ADD** to the same cull block

> **Note:** The two cull lines above are not in any task — add them to Task 1 Step 1.5 (cull block in `Level.update`) when implementing.
