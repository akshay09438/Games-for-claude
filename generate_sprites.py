"""
generate_sprites.py
Programmatic 16×16 pixel-art sprites drawn with pygame.draw primitives.
All sprites are returned as a dict of {name: pygame.Surface}.
Surfaces use colorkey (1,0,1) so backgrounds are transparent.
"""
import pygame
import math

CHROMA  = (1, 0, 1)
S       = 16   # base sprite size in pixels
SCALE   = 3    # render at 3× → 48×48 px — much more visible on screen
SS      = S * SCALE  # scaled size (48×48)
YELLOW  = (255, 215, 0)  # buckle colour


def _surf(w=S, h=S) -> pygame.Surface:
    """Create a blank surface with chroma-key background."""
    s = pygame.Surface((w, h))
    s.fill(CHROMA)
    s.set_colorkey(CHROMA)
    return s


def _scale(surf: pygame.Surface) -> pygame.Surface:
    return pygame.transform.scale(surf, (surf.get_width() * SCALE, surf.get_height() * SCALE))


def _flip_h(surf: pygame.Surface) -> pygame.Surface:
    return pygame.transform.flip(surf, True, False)


# ─────────────────────────────────────────────────────────────────────────────
# MARIO (small)
# ─────────────────────────────────────────────────────────────────────────────
HAT   = (186, 26,  26 )   # red
SKIN  = (251, 198, 148)   # skin
OVERL = (0,   84,  186)   # blue overalls
SHOE  = (101, 59,  25 )   # brown shoes
HAIR  = (101, 59,  25 )   # brown hair/moustache
SHIRT = (186, 26,  26 )   # shirt under overalls

def _mario_base(leg_r=False, arm_up=False) -> pygame.Surface:
    """Draw small Mario facing right (16×16)."""
    s = _surf()
    p = pygame.draw

    # Hat (row 1-2)
    p.rect(s, HAT,  (4, 0, 8, 2))
    p.rect(s, HAT,  (2, 2, 11, 2))
    # Hair/Skin face
    p.rect(s, SKIN, (5, 4, 6, 3))
    p.rect(s, HAIR, (5, 4, 2, 1))   # left sideburn
    # Eyes  (tiny — just 1px)
    p.rect(s, (0,0,0),   (8, 5, 1, 1))
    # Moustache
    p.rect(s, HAIR, (4, 7, 7, 1))
    # Body/overalls
    p.rect(s, OVERL, (3, 8, 9, 4))
    p.rect(s, SKIN,  (4, 8, 1, 2))  # right arm
    p.rect(s, SKIN,  (10,8, 1, 2))  # left arm
    # Buckles
    p.rect(s, YELLOW if not arm_up else SKIN, (5, 8, 1, 1))
    p.rect(s, YELLOW if not arm_up else SKIN, (9, 8, 1, 1))
    # Legs
    if leg_r:
        p.rect(s, OVERL, (3, 12, 3, 3))
        p.rect(s, SHOE,  (3, 15, 4, 1))
        p.rect(s, OVERL, (8, 12, 3, 2))
        p.rect(s, SHOE,  (7, 14, 4, 2))
    else:
        p.rect(s, OVERL, (3, 12, 3, 2))
        p.rect(s, SHOE,  (3, 14, 4, 2))
        p.rect(s, OVERL, (8, 12, 3, 2))
        p.rect(s, SHOE,  (8, 14, 4, 2))
    return s


def _mario_jump() -> pygame.Surface:
    """Mario jumping pose."""
    s = _surf()
    p = pygame.draw
    p.rect(s, HAT,  (4, 0, 8, 2))
    p.rect(s, HAT,  (2, 2, 12, 2))
    p.rect(s, SKIN, (5, 4, 6, 3))
    p.rect(s, (0,0,0), (8, 5, 1, 1))
    p.rect(s, HAIR, (4, 7, 7, 1))
    p.rect(s, OVERL, (3, 8, 9, 4))
    # Arms raised
    p.rect(s, SKIN, (2, 7, 1, 3))
    p.rect(s, SKIN, (12,7, 1, 3))
    # Legs spread
    p.rect(s, OVERL, (2, 12, 4, 2))
    p.rect(s, SHOE,  (1, 14, 4, 2))
    p.rect(s, OVERL, (9, 12, 4, 2))
    p.rect(s, SHOE,  (10,14, 4, 2))
    return s


def _mario_dead() -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    p.rect(s, HAT,  (4, 4, 8, 2))
    p.rect(s, SKIN, (5, 6, 6, 3))
    p.rect(s, (0,0,0), (8, 7, 1, 1))
    p.rect(s, HAIR, (4, 9, 7, 1))
    p.rect(s, OVERL, (3, 10, 9, 3))
    p.rect(s, SKIN, (2, 8, 1, 3))
    p.rect(s, SKIN, (12,8, 1, 3))
    p.rect(s, OVERL, (4, 13, 3, 2))
    p.rect(s, OVERL, (8, 13, 3, 2))
    return s


# Big Mario is small Mario scaled to 16×24 patch
def _mario_big_base(leg_r=False) -> pygame.Surface:
    s = pygame.Surface((16, 24))
    s.fill(CHROMA)
    s.set_colorkey(CHROMA)
    p = pygame.draw
    p.rect(s, HAT,  (4, 0, 8, 3))
    p.rect(s, HAT,  (2, 3, 12, 2))
    p.rect(s, SKIN, (4, 5, 8, 4))
    p.rect(s, (0,0,0), (9, 6, 1, 1))
    p.rect(s, HAIR, (4, 9, 8, 1))
    p.rect(s, OVERL, (2,10,12, 6))
    p.rect(s, SKIN, (1,10, 1, 3))
    p.rect(s, SKIN, (14,10,1, 3))
    if leg_r:
        p.rect(s, OVERL, (3,16, 4, 4))
        p.rect(s, SHOE,  (2,20, 5, 2))
        p.rect(s, OVERL, (9,16, 4, 3))
        p.rect(s, SHOE,  (8,19, 5, 2))
    else:
        p.rect(s, OVERL, (3,16, 4, 4))
        p.rect(s, SHOE,  (2,20, 5, 2))
        p.rect(s, OVERL, (9,16, 4, 4))
        p.rect(s, SHOE,  (9,20, 5, 2))
    return s


# Fire Mario — same but with white shirt accent
def _mario_fire_base(leg_r=False) -> pygame.Surface:
    s = _mario_big_base(leg_r)
    # Add white stripe to overalls
    pygame.draw.rect(s, (240,240,240), (5, 10, 6, 1))
    return s


# ─────────────────────────────────────────────────────────────────────────────
# GOOMBA
# ─────────────────────────────────────────────────────────────────────────────
GB  = (130, 90,  20 )   # brown body
GBD = (80,  40,  10 )   # dark brown
GE  = (250, 200, 160)   # tan face

def _goomba(foot_right=False) -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    # Body (mushroom-shaped)
    p.rect(s, GBD, (3, 0, 10, 2))    # dark top cap
    p.rect(s, GB,  (2, 2, 12, 8))    # main body
    p.rect(s, GE,  (3, 6, 10, 4))    # face
    # Eyes
    p.rect(s, (255,255,255), (4, 7, 2, 2))
    p.rect(s, (255,255,255), (10,7, 2, 2))
    p.rect(s, (0,0,0), (4, 7, 1, 1))
    p.rect(s, (0,0,0), (10,7, 1, 1))
    # Eyebrows (angry)
    p.rect(s, GBD, (4, 6, 3, 1))
    p.rect(s, GBD, (9, 6, 3, 1))
    # Feet
    if foot_right:
        p.rect(s, GBD, (1, 11, 5, 5))
        p.rect(s, GBD, (9, 12, 5, 4))
    else:
        p.rect(s, GBD, (1, 12, 5, 4))
        p.rect(s, GBD, (9, 11, 5, 5))
    return s


def _goomba_squish() -> pygame.Surface:
    s = _surf(16, 8)
    p = pygame.draw
    p.rect(s, GB,  (2, 0, 12, 5))
    p.rect(s, GE,  (3, 1, 10, 4))
    p.rect(s, (255,255,255), (4, 2, 2, 2))
    p.rect(s, (255,255,255), (10,2, 2, 2))
    p.rect(s, (0,0,0), (4, 2, 1, 1))
    p.rect(s, (0,0,0), (10,2, 1, 1))
    return s


# ─────────────────────────────────────────────────────────────────────────────
# KOOPA
# ─────────────────────────────────────────────────────────────────────────────
KS  = (60,  180, 60 )   # green shell
KSD = (30,  120, 30 )   # dark green
KE  = (250, 200, 160)   # skin
KY  = (220, 180, 0  )   # yellow belly

def _koopa(foot_right=False, row=0) -> pygame.Surface:
    """row 0=green, 1=red"""
    shell_col = (60,180,60) if row == 0 else (200,40,40)
    dark_col  = (30,120,30) if row == 0 else (140,20,20)
    s = _surf(16, 24)
    s.fill(CHROMA)
    s.set_colorkey(CHROMA)
    p = pygame.draw
    # Head
    p.rect(s, KE,   (4, 0, 8, 6))
    p.rect(s, (0,0,0), (9, 2, 2, 2))  # eyes
    p.rect(s, (255,255,255), (9, 2, 1, 1))
    # Shell
    p.rect(s, shell_col, (2, 6,12, 10))
    p.rect(s, dark_col,  (2, 6,12,  2))
    p.rect(s, KY,        (4, 8, 8,  6))
    # Shell ridge
    p.rect(s, dark_col, (7, 6, 2, 10))
    p.rect(s, dark_col, (2,10,12,  1))
    # Legs
    if foot_right:
        p.rect(s, KE, (3, 16, 3, 5))
        p.rect(s, KE, (9, 17, 3, 4))
    else:
        p.rect(s, KE, (3, 17, 3, 4))
        p.rect(s, KE, (9, 16, 3, 5))
    return s


def _koopa_shell(moving=False) -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    col  = (60,180,60)
    dark = (30,120,30)
    p.rect(s, col,  (2, 2,12,12))
    p.rect(s, dark, (2, 2,12, 2))
    p.rect(s, (220,180,0), (4, 4, 8, 8))
    p.rect(s, dark, (7, 2, 2,12))
    p.rect(s, dark, (2, 7,12, 1))
    if moving:
        # motion lines
        p.rect(s, (200,230,200), (0, 4, 2, 1))
        p.rect(s, (200,230,200), (0, 8, 2, 1))
        p.rect(s, (200,230,200), (14,4, 2, 1))
        p.rect(s, (200,230,200), (14,8, 2, 1))
    return s


# ─────────────────────────────────────────────────────────────────────────────
# TILES
# ─────────────────────────────────────────────────────────────────────────────
def _brick() -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    p.rect(s, (180, 80, 20), (0,0,16,16))   # orange-red
    # Mortar lines
    p.rect(s, (120,50,10), (0,4,16,1))
    p.rect(s, (120,50,10), (0,9,16,1))
    p.rect(s, (120,50,10), (0,14,16,1))
    p.rect(s, (120,50,10), (7,0,1,4))
    p.rect(s, (120,50,10), (7,10,1,4))
    p.rect(s, (120,50,10), (3,5,1,4))
    p.rect(s, (120,50,10), (11,5,1,4))
    p.rect(s, (120,50,10), (3,15,1,1))
    p.rect(s, (120,50,10), (11,15,1,1))
    return s


def _question_block(hit=False) -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    if hit:
        p.rect(s, (120,80,40), (0,0,16,16))
        p.rect(s, (80,50,20),  (1,1,14,14))
    else:
        p.rect(s, (200,150,0), (0,0,16,16))   # gold
        p.rect(s, (240,200,40),(1,1,14,14))
        # "?" mark
        p.rect(s, (200,150,0), (6,3,4,2))   # top of ?
        p.rect(s, (200,150,0), (9,5,2,3))   # right stroke
        p.rect(s, (200,150,0), (6,7,4,2))   # middle curve
        p.rect(s, (200,150,0), (7,11,2,2))  # dot
    return s


def _ground_tile() -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    p.rect(s, (90, 60, 10), (0,0,16,16))   # dirt
    p.rect(s, (60,150,30),  (0,0,16,3))    # grass strip on top
    p.rect(s, (50,130,20),  (0,0,1,3))
    p.rect(s, (50,130,20),  (15,0,1,3))
    # Pebbles
    p.rect(s, (70,45,8),  (3,5,2,2))
    p.rect(s, (70,45,8),  (9,8,2,2))
    p.rect(s, (70,45,8),  (12,4,2,2))
    return s


def _pipe_top() -> pygame.Surface:
    """Top section of a pipe (32×16 — wider than tile)."""
    s = pygame.Surface((32, 16))
    s.fill(CHROMA)
    s.set_colorkey(CHROMA)
    p = pygame.draw
    p.rect(s, (20,160,20),  (0,0,32,16))   # green
    p.rect(s, (10,120,10),  (0,0,32,4))    # dark top cap
    p.rect(s, (80,220,80),  (3,4, 4,12))   # highlight
    p.rect(s, (10,120,10),  (31,0,1,16))   # shadow right
    return s


def _pipe_body() -> pygame.Surface:
    """Pipe body section (32×16)."""
    s = pygame.Surface((32, 16))
    s.fill(CHROMA)
    s.set_colorkey(CHROMA)
    p = pygame.draw
    p.rect(s, (20,160,20), (2,0,28,16))
    p.rect(s, (80,220,80), (4,0,4,16))    # highlight
    p.rect(s, (10,120,10), (29,0,1,16))   # shadow
    return s


def _cloud() -> pygame.Surface:
    """Fluffy white cloud (48×24)."""
    s = pygame.Surface((48, 24))
    s.fill(CHROMA)
    s.set_colorkey(CHROMA)
    p = pygame.draw
    white = (255,255,255)
    shadow = (200,200,200)
    p.ellipse(s, white,  (4, 8,20,16))
    p.ellipse(s, white,  (12,2,24,18))
    p.ellipse(s, white,  (26,8,18,14))
    p.ellipse(s, shadow, (5,18,16,4))
    p.ellipse(s, shadow, (24,18,14,4))
    return s


# ─────────────────────────────────────────────────────────────────────────────
# ITEMS
# ─────────────────────────────────────────────────────────────────────────────
def _coin() -> pygame.Surface:
    s = _surf(8, 8)
    pygame.draw.ellipse(s, (255, 215, 0), (1, 0, 6, 8))
    pygame.draw.ellipse(s, (255, 240, 80),(2, 1, 4, 6))
    return s


def _mushroom() -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    p.rect(s, (200,40,40),  (4,0,8,6))    # red cap
    p.rect(s, (200,40,40),  (2,2,12,6))
    p.rect(s, (255,255,255),(5,2,2,2))     # white dots
    p.rect(s, (255,255,255),(10,3,2,2))
    p.rect(s, SKIN,         (4,8,8,8))     # stem
    p.rect(s, (255,255,255),(5,9,6,5))
    return s


def _fire_flower() -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    p.rect(s, (60,160,30), (7,6,2,10))   # stem
    p.ellipse(s, (255,60,0), (4,0,8,8))   # flower head
    p.ellipse(s, (255,200,0),(5,1,6,6))
    p.rect(s, (60,160,30), (4,8,4,2))
    p.rect(s, (60,160,30), (8,8,4,2))
    return s


def _star() -> pygame.Surface:
    s = _surf()
    p = pygame.draw
    c = (255, 220, 0)
    pts = []
    import math
    for i in range(5):
        a_out = math.radians(i * 72 - 90)
        a_in  = math.radians(i * 72 - 90 + 36)
        pts.append((8 + 7 * math.cos(a_out), 8 + 7 * math.sin(a_out)))
        pts.append((8 + 3 * math.cos(a_in),  8 + 3 * math.sin(a_in)))
    p.polygon(s, c, pts)
    return s


def _heart(hue: float = 0.0) -> pygame.Surface:
    """Hue 0–360. Returns a small colourful heart."""
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(hue / 360, 1.0, 1.0)
    col = (int(r*255), int(g*255), int(b*255))
    s = _surf(12, 12)
    p = pygame.draw
    p.circle(s, col, (4, 4), 3)
    p.circle(s, col, (8, 4), 3)
    pts = [(1,5),(6,11),(11,5)]
    p.polygon(s, col, pts)
    return s


def _fireball() -> pygame.Surface:
    s = _surf(8, 8)
    pygame.draw.circle(s, (255, 100, 0), (4,4), 4)
    pygame.draw.circle(s, (255, 220, 0), (4,4), 2)
    return s


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────────────────────
def build_sprites() -> dict:
    """
    Build and return all game sprites as a dict of {name: pygame.Surface}.
    Sprites are scaled 2× (32×32 for 16×16 sources; 64×48 for 32×24 etc.).
    """
    pygame.init()   # safe to call multiple times

    raw = {}

    # ── Mario (small) ─────────────────────────────────────────────────────────
    raw["mario_idle"]    = _mario_base(leg_r=False)
    raw["mario_walk1"]   = _mario_base(leg_r=False)
    raw["mario_walk2"]   = _mario_base(leg_r=True)
    raw["mario_walk3"]   = _mario_base(leg_r=False, arm_up=True)
    raw["mario_run1"]    = _mario_base(leg_r=False, arm_up=True)
    raw["mario_run2"]    = _mario_base(leg_r=True,  arm_up=True)
    raw["mario_jump"]    = _mario_jump()
    raw["mario_dead"]    = _mario_dead()

    # ── Mario (big) ────────────────────────────────────────────────────────────
    raw["mario_big_idle"]  = _mario_big_base(leg_r=False)
    raw["mario_big_walk1"] = _mario_big_base(leg_r=False)
    raw["mario_big_walk2"] = _mario_big_base(leg_r=True)
    raw["mario_big_run1"]  = _mario_big_base(leg_r=False)
    raw["mario_big_run2"]  = _mario_big_base(leg_r=True)
    raw["mario_big_jump"]  = _mario_big_base(leg_r=False)
    raw["mario_big_dead"]  = _mario_dead()

    # ── Mario (fire) ───────────────────────────────────────────────────────────
    raw["mario_fire_idle"]  = _mario_fire_base(leg_r=False)
    raw["mario_fire_walk1"] = _mario_fire_base(leg_r=False)
    raw["mario_fire_walk2"] = _mario_fire_base(leg_r=True)
    raw["mario_fire_run1"]  = _mario_fire_base(leg_r=False)
    raw["mario_fire_run2"]  = _mario_fire_base(leg_r=True)
    raw["mario_fire_jump"]  = _mario_fire_base(leg_r=False)

    # ── Enemies ────────────────────────────────────────────────────────────────
    raw["goomba_walk1"]  = _goomba(foot_right=False)
    raw["goomba_walk2"]  = _goomba(foot_right=True)
    raw["goomba_squish"] = _goomba_squish()

    raw["koopa_walk1"]   = _koopa(foot_right=False, row=0)
    raw["koopa_walk2"]   = _koopa(foot_right=True,  row=0)
    raw["koopa_r_walk1"] = _koopa(foot_right=False, row=1)
    raw["koopa_r_walk2"] = _koopa(foot_right=True,  row=1)
    raw["koopa_shell"]   = _koopa_shell(moving=False)
    raw["koopa_shell_moving"] = _koopa_shell(moving=True)

    # ── Tiles ──────────────────────────────────────────────────────────────────
    raw["brick"]           = _brick()
    raw["question"]        = _question_block(hit=False)
    raw["question_hit"]    = _question_block(hit=True)
    raw["ground"]          = _ground_tile()
    raw["pipe_top"]        = _pipe_top()
    raw["pipe_body"]       = _pipe_body()
    raw["cloud"]           = _cloud()

    # ── Items ──────────────────────────────────────────────────────────────────
    raw["coin"]            = _coin()
    raw["mushroom"]        = _mushroom()
    raw["fire_flower"]     = _fire_flower()
    raw["star"]            = _star()
    raw["fireball"]        = _fireball()

    # Hearts in rainbow (12 hues)
    for i in range(12):
        raw[f"heart_{i}"] = _heart(i * 30)

    # ── Scale and convert to display format for fast blitting ──────────────────
    sprites = {}
    for name, surf in raw.items():
        scaled = _scale(surf)
        converted = scaled.convert()   # match display pixel format — eliminates per-blit conversion
        converted.set_colorkey(CHROMA)
        sprites[name] = converted
        if name.startswith("mario"):
            flipped = _flip_h(converted)
            flipped.set_colorkey(CHROMA)
            sprites[name + "_left"] = flipped

    return sprites
