# Desktop Mario — Refinement Design Spec
**Date:** 2026-04-23  
**Status:** Approved  

## Context

Desktop Mario is a transparent always-on-top overlay game (Python + pygame-ce + Win32). It runs over the user's desktop wallpaper; there is no background — the chroma-key colour (1,0,1) is transparent. All sprites must be readable against any wallpaper. The game is an infinite auto-runner with procedural chunks, enemies, pits, and hearts. Lives/score/distance HUD is shown at the top.

## Core Design Constraint

> **Overlay-first**: every visual decision must account for the game rendering over an unknown desktop background. Sprites need dark outlines. No opaque background panels except the game-over overlay. Sound is low-volume by default.

---

## 1. Bug Fixes

| Bug | Root Cause | Fix |
|-----|-----------|-----|
| Respawn over pit | `respawn_x = camera.x + 0.35·screen` can land in a gap | Snap respawn_x to nearest ground tile x before spawning |
| HUD emoji hearts | `♡` (U+2661) may not render in Courier New on Windows | Use `*` for empty lives or draw filled/hollow rects |
| Enemy double-reverse | `vel_x == 0` triggers `reverse()` every frame the enemy is stopped against a wall | Add `_was_zeroed` flag; only reverse once per wall-contact episode |
| Physics first-frame settle | Mario spawns with `rect.bottom == GROUND_Y` — no overlap, falls 1-2 frames before landing | Spawn Mario 2px lower (`world_y += 2`) so rect overlaps ground tile immediately |
| Auto-jump chain | `_auto_jump_hold` can re-fire if Mario is still touching the obstacle after landing | Gate auto-jump on `_auto_jump_cd > 0` cooldown already present but not decremented properly |
| Fireball vs GroundTile | Already patched in previous session (rect sync after bounce) | Confirmed fixed — no action |

---

## 2. NES-Accurate Sprites with Dark Outlines

### Palette (exact NES)
| Name | Hex | Use |
|------|-----|-----|
| `HAT_RED` | `#AC3232` | Hat, shirt |
| `SKIN` | `#FBCB9E` | Face, hands |
| `OVERALLS` | `#3346B0` | Overalls |
| `SHOE` | `#8B5E3C` | Shoes, hair, moustache |
| `OUTLINE` | `#1A0A00` | 1px border on all sprites |
| `CHROMA` | `(1,0,1)` | Transparent background |

### Sprites to redraw (all in `generate_sprites.py`)
- **Mario small** (12×16): idle, walk1/2/3, jump, dead — facing right + auto-flipped left
- **Mario big** (12×24): idle, walk1/2/3, run1/2, jump, dead
- **Mario fire** (12×24): same as big but white shirt + overalls tint
- **Goomba** (16×16): walk1/2, squish — NES brown palette
- **Koopa** (12×24): walk1/2 green + red variants, shell, shell-moving
- **Piranha Plant** (16×24): extended + retracted frames, white lips, red head
- **Coin** (8×8): 3-frame spin (full→thin→full mirrored) — gold NES colour

### Outline technique
All sprites get a 1px dark (`OUTLINE`) border applied after drawing by scanning each pixel that is non-chroma and setting adjacent chroma pixels to `OUTLINE`. Implemented as a helper `_add_outline(surf)` in `generate_sprites.py`.

---

## 3. Collectible Coins

### `entities/coin.py` — `Coin` class
- **Spawned by:** `QuestionTile.on_hit_from_below` (arc bounce, then rests), chunk commands `("coin", rel_x, rel_y)` (static placement)
- **Animation:** 3-frame spin cycling at 0.12 s/frame using sprites `coin_spin1/2/3`
- **Collection:** AABB overlap with Mario → `+SCORE_COIN`, `particles.add_coin_popup`, `sounds.play("coin")`, `self.dead = True`
- **Arc bounce:** When ejected from a block, `vel_y = -300`, `vel_x = 0`, gravity pulls it back. After one bounce it becomes static (stops at block top).

### Level integration
- New chunk command `("coin", rel_x, rel_y)` places a static `Coin`
- `Level` manages `self.coins: list` — updated and drawn alongside enemies
- Culled with same camera-left logic as enemies

---

## 4. Real Power-Up Items

### `entities/item.py` — `Mushroom` and `FireFlower` classes

**Mushroom:**
- Spawned at `(block_x, block_y - TILE_SIZE)` by `QuestionTile` when contents == `"mushroom"`
- Slides right at 80 px/s, bounces off walls, rides on solid tiles via `resolve_tile_collisions`
- On Mario contact: `mario.grow()` + `sounds.play("powerup")` + `self.dead = True`

**FireFlower:**
- Spawned at `(block_x, block_y - TILE_SIZE)` when contents == `"fire_flower"` — stays put (no velocity)
- On Mario contact: `mario.become_fire()` + `sounds.play("powerup")` + `self.dead = True`
- `Mario.become_fire()`: if form != FIRE set form = FIRE

**QuestionTile contents assignment:**
- Chunk command can optionally specify contents: `("question", rel_x, rel_y, "mushroom")` or `("question", rel_x, rel_y, "fire_flower")`
- If no 4th arg (existing chunks), `Level._spawn_chunk` assigns randomly: 70% coin, 20% mushroom, 10% fire_flower
- `QuestionTile.__init__` accepts `contents` param (default `"coin"`)

### `Mario.become_fire()`
New method in `entities/mario.py`. Sets `self.form = FIRE`, updates rect, triggers invincibility flash.

---

## 5. Piranha Plant

### `entities/piranha.py` — `Piranha` class
- **Spawn:** `("piranha", rel_x)` chunk command — placed at the pipe's top tile
- **Behaviour:** Cycles RETRACTED (1.0 s) → RISING (0.4 s) → EXTENDED (1.0 s) → FALLING (0.4 s) → repeat
- **Collision:** Only when EXTENDED or RISING — Mario contact → `mario.take_damage()`; fireball contact → `self.dead = True`, score
- **Sprite:** `piranha_out`, `piranha_in` — 16×24 NES-style (red head, white lips, green stem)
- **Safe window:** Mario can dash through when RETRACTED — classic Mario timing mechanic

### Level integration
- `Level.enemies` already handles generic enemy list; `Piranha` added there
- `Piranha.check_mario_collision(mario)` and `check_fireball(fb)` follow the same protocol as Goomba/Koopa
- Piranha does NOT use `resolve_tile_collisions` — it is anchored to its spawn position

---

## 6. Moving Platforms

### `world/platform.py` — `MovingPlatform` class (replaces unused `Platform`)
- **Variants:** `horizontal` (patrols between `x_min` and `x_max`) and `vertical` (patrols between `y_min` and `y_max`)
- **Tile-like interface:** Has `.rect` and `.solid = True` so `resolve_tile_collisions` works
- **Mario riding:** Each frame, if Mario's `rect.bottom` equals platform's `rect.top` (within 4px), Mario's `world_x += platform.vel_x * dt` and `world_y` is corrected to stay on top
- **Chunk command:** `("moving_platform", rel_x, rel_y, width_tiles, "horizontal"|"vertical", travel_tiles)`
- **Storage:** `MovingPlatform` objects live in both `level.tiles` (so `resolve_tile_collisions` finds them) and a secondary `level._moving_platforms` list (so `level.update` can call `.update(dt)` on them). Culled from both lists together.
- **Update:** `level.update()` calls `p.update(dt)` on all `_moving_platforms` each frame; their `.rect` is updated in-place so collision is always current.

### Rendering
- Moving platforms drawn as brick-coloured tiles in `level.draw()`
- Use `"brick"` sprite tiled across width

---

## 7. 8-bit Sound (synthesised)

### `systems/sound.py` — `SoundSystem` class
- Initialised once in `Game.__init__` via `pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)`
- Generates `pygame.mixer.Sound` objects from raw byte arrays (no external files, no numpy)
- **Square wave generator:** `_square_wave(freq_hz, duration_s, volume=0.3)` — fills a `bytearray` with alternating high/low int16 values at the given frequency
- **Sounds:**
  | Name | Description |
  |------|-------------|
  | `jump` | 200 Hz → 400 Hz sweep, 0.12 s |
  | `coin` | 800 Hz blip, 0.08 s |
  | `stomp` | 150 Hz thud, 0.10 s |
  | `death` | 440→220→110 Hz descending, 0.6 s |
  | `powerup` | 200→300→400→600 Hz arpeggio, 0.5 s |
  | `fireball` | 300 Hz buzz, 0.06 s |
  | `brick_break` | 250 Hz crash, 0.12 s |
- `SoundSystem.play(name)` — plays non-blocking; silently ignores missing names
- Volume default: 0.25 (quiet, non-intrusive in overlay mode)
- **Singleton pattern:** `systems/sound.py` exposes a module-level `sounds = SoundSystem()` instance. Any module that needs sound does `from systems.sound import sounds; sounds.play("coin")`. No constructor threading needed.

---

## 8. New Chunk Types (10+)

All new chunks added to `NORMAL_CHUNKS` and `GAP_CHUNKS` in `world/level.py`.

| Name | Description |
|------|-------------|
| Staircase Up | 5 single-tile platforms rising left-to-right like steps |
| Staircase Down | Inverse — forces Mario to jump down carefully |
| Coin Row | 8 coins in a horizontal line 3 tiles above ground |
| Pipe Gauntlet | 4 pipes of heights 2/3/2/3 with piranhas in two of them |
| Platform Hop | 6 small (2-tile) platforms spaced 3 tiles apart |
| Valley | Platform on left half, gap in center, platform on right — moving platform bridges it |
| Coin Block Heaven | 9 question blocks in a 3×3 grid, all coins |
| Castle Bricks | Denser brick placement, red koopas, no question blocks |
| Inverted Ceiling | Row of bricks at the top of the screen, coins underneath reachable only by jumping |
| Enemy Gauntlet | Dense goomba + koopa wave, no platforms |
| Piranha Row | 3 pipes with piranhas at different phases |
| Double Gap | Two 3-tile pits separated by a 4-tile safe platform |
| Moving Bridge | Gap chunk where a moving platform is the only way across |

---

## 9. Architecture Summary

### New files
| File | Purpose |
|------|---------|
| `entities/coin.py` | Collectible coin entity |
| `entities/item.py` | Mushroom + FireFlower power-up items |
| `entities/piranha.py` | Piranha Plant enemy |
| `systems/sound.py` | Square-wave sound synthesis |

### Modified files
| File | Changes |
|------|---------|
| `generate_sprites.py` | Full NES sprite redraw + `_add_outline()` helper |
| `entities/mario.py` | `become_fire()`, spawn-position fix, auto-jump cd fix |
| `entities/goomba.py` | Double-reverse fix |
| `world/tile.py` | `QuestionTile` spawns item entities, emits sound |
| `world/platform.py` | Full rewrite as `MovingPlatform` |
| `world/level.py` | 10+ new chunks, coin list, item list, piranha spawning, moving platform list |
| `game.py` | Sound init, coin/item/moving-platform update+draw calls |
| `ui/hud.py` | Replace `♡` with safe ASCII fallback |

### Unchanged files
`systems/physics.py`, `systems/camera.py`, `systems/particle.py`, `entities/koopa.py`, `entities/fireball.py`, `entities/heart.py`, `settings.py` (minor constant additions only), `window_manager.py`, `main.py`

---

## Out of Scope
- Bullet Bills / cannons (too visually chaotic on desktop overlay)
- Underground / sky background themes (no opaque backgrounds in overlay mode)
- Flagpole / end-of-world (infinite runner — no end)
- Multiplayer, leaderboards, save state
