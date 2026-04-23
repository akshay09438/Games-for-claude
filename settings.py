"""
settings.py — All game constants in one place.
"""
import pygame

# ── Window ────────────────────────────────────────────────────────────────────
SCREEN_WIDTH  = 1920
SCREEN_HEIGHT = 1080
FPS           = 60

# Chroma-key colour: rendered pixels of this exact colour become transparent.
# Must NOT appear in any sprite. Near-black magenta (1,0,1) is safe.
CHROMA_KEY = (1, 0, 1)

# ── Tile / Sprite sizes ───────────────────────────────────────────────────────
TILE_SIZE    = 48          # on-screen pixel size (sprites are 16 px, scaled ×3)
SPRITE_SCALE = 3

# ── Ground ────────────────────────────────────────────────────────────────────
GROUND_Y      = SCREEN_HEIGHT - TILE_SIZE * 2   # top-edge of ground strip
GROUND_HEIGHT = TILE_SIZE * 2

# ── Physics ───────────────────────────────────────────────────────────────────
GRAVITY           = 1800   # px / s²
WALK_ACCEL        = 1200   # px / s²
RUN_ACCEL         = 2000   # px / s²
MAX_WALK_SPEED    = 200    # px / s  (auto-run speed)
MAX_RUN_SPEED     = 380    # px / s  (SHIFT speed)
JUMP_VELOCITY     = -800   # px / s  — enough to clear 4-tile platforms
MIN_JUMP_VELOCITY = -380   # px / s  — vel_y is clamped to this on early SPACE release (short-hop)
HOLD_JUMP_GRAVITY = 1000   # gravity while holding SPACE (higher = less floaty)
FRICTION          = 0.75   # friction when no input
STOMP_BOUNCE      = -320   # upward velocity after stomping an enemy

# ── Enemy speeds ──────────────────────────────────────────────────────────────
GOOMBA_SPEED  = 60         # px / s
KOOPA_SPEED   = 50         # px / s
SHELL_SPEED   = 300        # px / s
HEART_SPEED_MIN = 80
HEART_SPEED_MAX = 140
FIREBALL_SPEED  = 400      # px / s
CLOUD_SPEED     = 20       # px / s (decoration only)

# ── Score values ──────────────────────────────────────────────────────────────
SCORE_POWERUP        = 0     # power-ups give no score (just the upgrade)
SCORE_GOOMBA_STOMP   = 100
SCORE_KOOPA_STOMP    = 100
SCORE_SHELL_KILL     = 200
SCORE_FIREBALL_KILL  = 200
SCORE_COIN           = 100
SCORE_QUESTION_HIT   = 100
SCORE_HEART          = 50
SCORE_BRICK_BREAK    = 50

# ── Camera ────────────────────────────────────────────────────────────────────
CAMERA_OFFSET = 0.35       # Mario sits at 35% from left edge

# ── Invincibility star ────────────────────────────────────────────────────────
STAR_DURATION = 8.0        # seconds

# ── Colours (for HUD / primitives; NOT used as chroma key) ───────────────────
WHITE  = (255, 255, 255)
BLACK  = (0,   0,   0  )
YELLOW = (255, 220, 0  )
RED    = (200, 40,  40 )

# ── Lives / Difficulty ────────────────────────────────────────────────────────
INITIAL_LIVES  = 3
BASE_WALK_SPEED = 200   # px/s  (difficulty scaling adjusts MAX_WALK_SPEED/MAX_RUN_SPEED)
BASE_RUN_SPEED  = 380

# ── Paths ─────────────────────────────────────────────────────────────────────
import os, pathlib
ROOT_DIR        = pathlib.Path(__file__).parent
ASSETS_DIR      = ROOT_DIR / "assets"
SPRITES_DIR     = ASSETS_DIR / "sprites"
HIGH_SCORE_FILE = pathlib.Path.home() / ".desktop_mario_score"
