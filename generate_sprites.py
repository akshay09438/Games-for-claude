"""
generate_sprites.py — NES-faithful pixel-art sprites drawn with pygame primitives.
All sprites use chroma-key (1,0,1) backgrounds. Dark outlines added after 3× scaling
so sprites are legible on any desktop background (overlay mode).
"""
import pygame
import math

CHROMA = (1, 0, 1)
S      = 16          # base sprite unit (pixels)
SCALE  = 3           # display scale: 16 → 48 px

# ── NES palette ───────────────────────────────────────────────────────────────
_R  = (172,  50,  50)   # red   — hat, shirt
_SK = (252, 188, 116)   # skin  — face, hands
_H  = (132,  68,   0)   # brown — hair, moustache, shoes
_U  = (  0,  60, 188)   # blue  — overalls
_Y  = (220, 180,   0)   # yellow — buckle, coin
_GB = (130,  90,  20)   # goomba body brown
_GD = ( 80,  40,  10)   # goomba dark
_GT = (220, 160, 100)   # goomba tan face
_KG = ( 60, 180,  60)   # koopa green shell
_KR = (200,  50,  50)   # koopa red shell
_KD = ( 30, 120,  30)   # koopa dark green
_KY = (220, 180,   0)   # koopa yellow belly
_KS = (252, 188, 116)   # koopa skin
_PG = ( 20, 160,  20)   # piranha green stem
_PD = ( 10, 100,  10)   # piranha dark stem
_PR = (200,  40,  40)   # piranha red head
_PW = (255, 255, 255)   # piranha white lips


def _surf(w=S, h=S) -> pygame.Surface:
    su = pygame.Surface((w, h))
    su.fill(CHROMA)
    su.set_colorkey(CHROMA)
    return su


def _scale(surf: pygame.Surface) -> pygame.Surface:
    return pygame.transform.scale(
        surf, (surf.get_width() * SCALE, surf.get_height() * SCALE)
    )


def _flip_h(surf: pygame.Surface) -> pygame.Surface:
    return pygame.transform.flip(surf, True, False)


def _add_outline(surf: pygame.Surface) -> pygame.Surface:
    """1px dark outline on every non-transparent pixel (applied at display scale)."""
    OUTLINE = (20, 10, 0)
    w, h = surf.get_size()
    out = surf.copy()
    for y in range(h):
        for x in range(w):
            if surf.get_at((x, y))[:3] == CHROMA:
                continue
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    if surf.get_at((nx, ny))[:3] == CHROMA:
                        out.set_at((nx, ny), OUTLINE)
    return out


def _r(s, col, x, y, w=1, h=1):
    """Shorthand: draw a rectangle of given colour on surface s."""
    pygame.draw.rect(s, col, (x, y, w, h))


# ─────────────────────────────────────────────────────────────────────────────
# MARIO (small) — 16×16
# ─────────────────────────────────────────────────────────────────────────────
def _mario_s(leg_r=False, jump=False, dead=False) -> pygame.Surface:
    s = _surf(16, 16)

    # Hat
    _r(s, _R,  4, 0, 6, 1)
    _r(s, _R,  3, 1, 8, 1)
    _r(s, _R,  2, 2,10, 2)

    # Hair / face
    _r(s, _H,  3, 4, 3, 1)   # hair left
    _r(s, _SK, 5, 4, 6, 2)   # face
    _r(s, _H,  6, 5, 1, 1)   # pupil
    _r(s, _H,  4, 6, 6, 1)   # moustache

    # Body
    _r(s, _U,  4, 7, 7, 4)
    _r(s, _SK, 3, 7, 1, 2)   # left arm
    _r(s, _SK,11, 7, 1, 2)   # right arm
    _r(s, _Y,  5, 8, 1, 1)   # left buckle
    _r(s, _Y,  9, 8, 1, 1)   # right buckle

    if dead:
        _r(s, _U,  4,11, 3, 3)
        _r(s, _H,  3,14, 4, 2)
        _r(s, _U,  8,11, 3, 3)
        _r(s, _H,  8,14, 4, 2)
    elif jump:
        _r(s, _U,  3,11, 4, 2)
        _r(s, _H,  2,13, 4, 2)
        _r(s, _U,  8,11, 4, 2)
        _r(s, _H,  9,13, 4, 2)
    elif leg_r:
        _r(s, _U,  4,11, 3, 2)
        _r(s, _H,  3,13, 4, 2)
        _r(s, _U,  8,11, 4, 2)
        _r(s, _H,  7,13, 5, 2)
    else:
        _r(s, _U,  4,11, 3, 2)
        _r(s, _H,  3,13, 4, 2)
        _r(s, _U,  8,11, 3, 2)
        _r(s, _H,  8,13, 4, 2)

    return s


# ─────────────────────────────────────────────────────────────────────────────
# MARIO (big) — 16×24
# ─────────────────────────────────────────────────────────────────────────────
def _mario_b(leg_r=False, jump=False, dead=False) -> pygame.Surface:
    s = _surf(16, 24)

    # Hat
    _r(s, _R,  4, 0, 7, 1)
    _r(s, _R,  3, 1, 9, 1)
    _r(s, _R,  2, 2,11, 2)

    # Hair / face
    _r(s, _H,  3, 4, 4, 1)
    _r(s, _SK, 5, 4, 7, 3)
    _r(s, _H,  6, 5, 1, 1)   # pupil
    _r(s, _H,  4, 7, 7, 1)   # moustache

    # Body / overalls
    _r(s, _SK, 3, 8, 1, 3)   # left arm
    _r(s, _SK,12, 8, 1, 3)   # right arm
    _r(s, _U,  4, 8, 8, 6)
    _r(s, _Y,  5, 9, 1, 1)
    _r(s, _Y,  9, 9, 1, 1)

    # Legs
    if dead:
        _r(s, _U,  4,14, 3, 5)
        _r(s, _H,  3,19, 5, 3)
        _r(s, _U,  8,14, 3, 5)
        _r(s, _H,  8,19, 5, 3)
    elif jump:
        _r(s, _U,  3,14, 4, 4)
        _r(s, _H,  2,18, 5, 3)
        _r(s, _U,  8,14, 4, 4)
        _r(s, _H,  9,18, 5, 3)
    elif leg_r:
        _r(s, _U,  4,14, 3, 4)
        _r(s, _H,  3,18, 5, 3)
        _r(s, _U,  8,14, 4, 4)
        _r(s, _H,  7,18, 5, 3)
    else:
        _r(s, _U,  4,14, 3, 4)
        _r(s, _H,  3,18, 5, 3)
        _r(s, _U,  8,14, 3, 4)
        _r(s, _H,  8,18, 5, 3)

    return s


def _mario_f(leg_r=False, jump=False) -> pygame.Surface:
    """Fire Mario = Big Mario with white shirt stripe."""
    s = _mario_b(leg_r=leg_r, jump=jump)
    # White stripe across shirt area
    _r(s, (240, 240, 240), 5, 8, 6, 1)
    return s


# ─────────────────────────────────────────────────────────────────────────────
# GOOMBA — 16×16
# ─────────────────────────────────────────────────────────────────────────────
def _goomba(foot_r=False) -> pygame.Surface:
    s = _surf(16, 16)
    _r(s, _GD, 3, 0,10, 2)   # dark cap
    _r(s, _GB, 2, 2,12, 8)   # body
    _r(s, _GT, 3, 6,10, 4)   # face
    _r(s, (255,255,255), 4, 7, 2, 2)   # left eye white
    _r(s, (255,255,255),10, 7, 2, 2)   # right eye white
    _r(s, _GD, 4, 7, 1, 1)   # left pupil
    _r(s, _GD,10, 7, 1, 1)   # right pupil
    _r(s, _GD, 4, 6, 3, 1)   # left brow
    _r(s, _GD, 9, 6, 3, 1)   # right brow
    if foot_r:
        _r(s, _GD, 1,11, 5, 5)
        _r(s, _GD, 9,12, 5, 4)
    else:
        _r(s, _GD, 1,12, 5, 4)
        _r(s, _GD, 9,11, 5, 5)
    return s


def _goomba_squish() -> pygame.Surface:
    s = _surf(16, 8)
    _r(s, _GB, 2, 0,12, 5)
    _r(s, _GT, 3, 1,10, 4)
    _r(s, (255,255,255), 4, 2, 2, 2)
    _r(s, (255,255,255),10, 2, 2, 2)
    _r(s, _GD, 4, 2, 1, 1)
    _r(s, _GD,10, 2, 1, 1)
    return s


# ─────────────────────────────────────────────────────────────────────────────
# KOOPA — 16×24
# ─────────────────────────────────────────────────────────────────────────────
def _koopa(foot_r=False, red=False) -> pygame.Surface:
    sc = _KR if red else _KG
    sd = (140, 20, 20) if red else _KD
    s = _surf(16, 24)
    # Head
    _r(s, _KS, 4, 0, 8, 6)
    _r(s, (0,0,0), 9, 2, 2, 2)
    _r(s, (255,255,255), 9, 2, 1, 1)
    # Shell
    _r(s, sc,  2, 6,12,10)
    _r(s, sd,  2, 6,12, 2)
    _r(s, _KY, 4, 8, 8, 6)
    _r(s, sd,  7, 6, 2,10)
    _r(s, sd,  2,10,12, 1)
    # Legs
    if foot_r:
        _r(s, _KS, 3,16, 3, 5)
        _r(s, _KS, 9,17, 3, 4)
    else:
        _r(s, _KS, 3,17, 3, 4)
        _r(s, _KS, 9,16, 3, 5)
    return s


def _koopa_shell(moving=False) -> pygame.Surface:
    s = _surf(16, 16)
    _r(s, _KG, 2, 2,12,12)
    _r(s, _KD, 2, 2,12, 2)
    _r(s, _KY, 4, 4, 8, 8)
    _r(s, _KD, 7, 2, 2,12)
    _r(s, _KD, 2, 7,12, 1)
    if moving:
        _r(s, (160,220,160), 0, 4, 2, 1)
        _r(s, (160,220,160), 0, 8, 2, 1)
        _r(s, (160,220,160),14, 4, 2, 1)
        _r(s, (160,220,160),14, 8, 2, 1)
    return s


# ─────────────────────────────────────────────────────────────────────────────
# PIRANHA PLANT — 16×24
# ─────────────────────────────────────────────────────────────────────────────
def _piranha(extended=True) -> pygame.Surface:
    s = _surf(16, 24)
    if extended:
        # Head (top 12 px)
        _r(s, _PR, 2, 0,12,10)
        _r(s, _PW, 2, 2,12, 2)   # lips top
        _r(s, _PW, 2, 6,12, 2)   # lips bottom
        _r(s, (0,0,0), 4, 3, 2, 2)    # left tooth
        _r(s, (0,0,0),10, 3, 2, 2)    # right tooth
        stem_start = 10
    else:
        stem_start = 0
    # Stem (center 4px wide)
    _r(s, _PG, 6, stem_start, 4, 24 - stem_start)
    _r(s, _PD, 7, stem_start, 2, 24 - stem_start)
    return s


# ─────────────────────────────────────────────────────────────────────────────
# TILES
# ─────────────────────────────────────────────────────────────────────────────
def _brick() -> pygame.Surface:
    s = _surf()
    _r(s, (180, 80, 20), 0,0,16,16)
    _r(s, (120,50,10),  0,4,16, 1)
    _r(s, (120,50,10),  0,9,16, 1)
    _r(s, (120,50,10),  0,14,16,1)
    _r(s, (120,50,10),  7,0, 1, 4)
    _r(s, (120,50,10),  7,10,1, 4)
    _r(s, (120,50,10),  3,5, 1, 4)
    _r(s, (120,50,10), 11,5, 1, 4)
    return s


def _question_block(hit=False) -> pygame.Surface:
    s = _surf()
    if hit:
        _r(s, (100,70,30),  0,0,16,16)
        _r(s, (70,45,15),   1,1,14,14)
    else:
        _r(s, (200,150, 0), 0,0,16,16)
        _r(s, (240,200,40), 1,1,14,14)
        _r(s, (200,150, 0), 6,3, 4, 2)
        _r(s, (200,150, 0), 9,5, 2, 3)
        _r(s, (200,150, 0), 6,7, 4, 2)
        _r(s, (200,150, 0), 7,11,2, 2)
    return s


def _ground_tile() -> pygame.Surface:
    s = _surf()
    _r(s, (90,60,10),  0,0,16,16)
    _r(s, (60,150,30), 0,0,16, 3)
    _r(s, (50,130,20), 0,0, 1, 3)
    _r(s, (50,130,20),15,0, 1, 3)
    _r(s, (70,45, 8),  3,5, 2, 2)
    _r(s, (70,45, 8),  9,8, 2, 2)
    _r(s, (70,45, 8), 12,4, 2, 2)
    return s


def _pipe_top() -> pygame.Surface:
    s = pygame.Surface((32, 16)); s.fill(CHROMA); s.set_colorkey(CHROMA)
    _r(s, (20,160,20),  0,0,32,16)
    _r(s, (10,120,10),  0,0,32, 4)
    _r(s, (80,220,80),  3,4, 4,12)
    _r(s, (10,120,10), 31,0, 1,16)
    return s


def _pipe_body() -> pygame.Surface:
    s = pygame.Surface((32, 16)); s.fill(CHROMA); s.set_colorkey(CHROMA)
    _r(s, (20,160,20),  2,0,28,16)
    _r(s, (80,220,80),  4,0, 4,16)
    _r(s, (10,120,10), 29,0, 1,16)
    return s


def _cloud() -> pygame.Surface:
    s = pygame.Surface((48, 24)); s.fill(CHROMA); s.set_colorkey(CHROMA)
    p = pygame.draw
    p.ellipse(s, (255,255,255), ( 4, 8,20,16))
    p.ellipse(s, (255,255,255), (12, 2,24,18))
    p.ellipse(s, (255,255,255), (26, 8,18,14))
    p.ellipse(s, (200,200,200), ( 5,18,16, 4))
    p.ellipse(s, (200,200,200), (24,18,14, 4))
    return s


# ─────────────────────────────────────────────────────────────────────────────
# ITEMS
# ─────────────────────────────────────────────────────────────────────────────
def _coin_spin(frame: int) -> pygame.Surface:
    """3-frame coin spin: 0=full, 1=thin, 2=full (same as 0)."""
    s = _surf(8, 8)
    if frame == 1:   # thin
        _r(s, _Y, 3, 0, 2, 8)
        _r(s, (255,240,80), 3, 1, 2, 6)
    else:            # full circle
        pygame.draw.ellipse(s, _Y,           (1,0,6,8))
        pygame.draw.ellipse(s, (255,240,80), (2,1,4,6))
    return s


def _mushroom() -> pygame.Surface:
    s = _surf()
    _r(s, (200,40,40), 4,0, 8,6)
    _r(s, (200,40,40), 2,2,12,6)
    _r(s, (255,255,255), 5,2, 2,2)
    _r(s, (255,255,255),10,3, 2,2)
    _r(s, _SK, 4,8, 8,8)
    _r(s, (255,255,255),5,9, 6,5)
    return s


def _fire_flower() -> pygame.Surface:
    s = _surf()
    _r(s, (60,160,30), 7,6, 2,10)
    pygame.draw.ellipse(s, (255,60,0),   (4,0,8,8))
    pygame.draw.ellipse(s, (255,200,0),  (5,1,6,6))
    _r(s, (60,160,30), 4,8, 4,2)
    _r(s, (60,160,30), 8,8, 4,2)
    return s


def _star() -> pygame.Surface:
    s = _surf()
    pts = []
    for i in range(5):
        ao = math.radians(i * 72 - 90)
        ai = math.radians(i * 72 - 90 + 36)
        pts.append((8 + 7*math.cos(ao), 8 + 7*math.sin(ao)))
        pts.append((8 + 3*math.cos(ai), 8 + 3*math.sin(ai)))
    pygame.draw.polygon(s, (255,220,0), pts)
    return s


def _heart(hue: float = 0.0) -> pygame.Surface:
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(hue / 360, 1.0, 1.0)
    col = (int(r*255), int(g*255), int(b*255))
    s = _surf(12, 12)
    pygame.draw.circle(s, col, (4, 4), 3)
    pygame.draw.circle(s, col, (8, 4), 3)
    pygame.draw.polygon(s, col, [(1,5),(6,11),(11,5)])
    return s


def _fireball() -> pygame.Surface:
    s = _surf(8, 8)
    pygame.draw.circle(s, (255,100,0), (4,4), 4)
    pygame.draw.circle(s, (255,220,0), (4,4), 2)
    return s


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────────────────────
def build_sprites() -> dict:
    pygame.init()

    raw = {}

    # Mario small
    raw["mario_idle"]   = _mario_s()
    raw["mario_walk1"]  = _mario_s()
    raw["mario_walk2"]  = _mario_s(leg_r=True)
    raw["mario_walk3"]  = _mario_s()
    raw["mario_run1"]   = _mario_s(leg_r=False)
    raw["mario_run2"]   = _mario_s(leg_r=True)
    raw["mario_jump"]   = _mario_s(jump=True)
    raw["mario_dead"]   = _mario_s(dead=True)

    # Mario big
    raw["mario_big_idle"]  = _mario_b()
    raw["mario_big_walk1"] = _mario_b()
    raw["mario_big_walk2"] = _mario_b(leg_r=True)
    raw["mario_big_walk3"] = _mario_b()
    raw["mario_big_run1"]  = _mario_b()
    raw["mario_big_run2"]  = _mario_b(leg_r=True)
    raw["mario_big_jump"]  = _mario_b(jump=True)
    raw["mario_big_dead"]  = _mario_b(dead=True)

    # Mario fire
    raw["mario_fire_idle"]  = _mario_f()
    raw["mario_fire_walk1"] = _mario_f()
    raw["mario_fire_walk2"] = _mario_f(leg_r=True)
    raw["mario_fire_walk3"] = _mario_f()
    raw["mario_fire_run1"]  = _mario_f()
    raw["mario_fire_run2"]  = _mario_f(leg_r=True)
    raw["mario_fire_jump"]  = _mario_f(jump=True)

    # Enemies
    raw["goomba_walk1"]  = _goomba(foot_r=False)
    raw["goomba_walk2"]  = _goomba(foot_r=True)
    raw["goomba_squish"] = _goomba_squish()

    raw["koopa_walk1"]        = _koopa(foot_r=False, red=False)
    raw["koopa_walk2"]        = _koopa(foot_r=True,  red=False)
    raw["koopa_r_walk1"]      = _koopa(foot_r=False, red=True)
    raw["koopa_r_walk2"]      = _koopa(foot_r=True,  red=True)
    raw["koopa_shell"]        = _koopa_shell(moving=False)
    raw["koopa_shell_moving"] = _koopa_shell(moving=True)

    raw["piranha_out"] = _piranha(extended=True)
    raw["piranha_in"]  = _piranha(extended=False)

    # Tiles
    raw["brick"]        = _brick()
    raw["question"]     = _question_block(hit=False)
    raw["question_hit"] = _question_block(hit=True)
    raw["ground"]       = _ground_tile()
    raw["pipe_top"]     = _pipe_top()
    raw["pipe_body"]    = _pipe_body()
    raw["cloud"]        = _cloud()

    # Items
    raw["coin_spin1"] = _coin_spin(0)
    raw["coin_spin2"] = _coin_spin(1)
    raw["coin_spin3"] = _coin_spin(2)
    raw["coin"]       = _coin_spin(0)   # alias for particles
    raw["mushroom"]   = _mushroom()
    raw["fire_flower"]= _fire_flower()
    raw["star"]       = _star()
    raw["fireball"]   = _fireball()

    # Hearts (12 rainbow hues)
    for i in range(12):
        raw[f"heart_{i}"] = _heart(i * 30)

    # Scale → outline → convert
    sprites = {}
    for name, surf in raw.items():
        scaled   = _scale(surf)
        outlined = _add_outline(scaled)
        converted = outlined.convert()
        converted.set_colorkey(CHROMA)
        sprites[name] = converted
        # Auto-generate _left variants for Mario sprites
        if name.startswith("mario"):
            fl = _flip_h(converted)
            fl.set_colorkey(CHROMA)
            sprites[name + "_left"] = fl

    return sprites
