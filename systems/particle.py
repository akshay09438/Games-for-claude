"""
systems/particle.py — Lightweight particle system.
All particles are pure pygame.draw — no extra sprites needed.
"""
import pygame
import random
import math
import settings as S


class _Particle:
    __slots__ = ["x","y","vx","vy","life","max_life","color","size","kind","text","font"]

    def __init__(self, x, y, vx, vy, life, color, size=4, kind="square", text=None, font=None):
        self.x       = float(x)
        self.y       = float(y)
        self.vx      = float(vx)
        self.vy      = float(vy)
        self.life    = float(life)
        self.max_life= float(life)
        self.color   = color
        self.size    = size
        self.kind    = kind   # "square" | "circle" | "text"
        self.text    = text
        self.font    = font


class ParticleSystem:
    def __init__(self):
        self._particles: list[_Particle] = []
        self._font = None

    def _get_font(self, size=14):
        if self._font is None:
            self._font = pygame.font.SysFont("Arial", size, bold=True)
        return self._font

    # ── Emitters ──────────────────────────────────────────────────────────────
    def add_coin_popup(self, wx: float, wy: float):
        self._particles.append(_Particle(
            wx, wy, 0, -80, 0.8,
            (255, 215, 0), size=8, kind="circle"
        ))
        self.add_score_text(wx, wy, "+100")

    def add_score_text(self, wx: float, wy: float, text: str):
        self._particles.append(_Particle(
            wx, wy, 0, -60, 1.0,
            (255, 255, 255), size=14, kind="text", text=text,
            font=self._get_font(14)
        ))

    def add_block_debris(self, wx: float, wy: float):
        for _ in range(6):
            angle  = random.uniform(0, math.pi * 2)
            speed  = random.uniform(80, 200)
            self._particles.append(_Particle(
                wx, wy,
                math.cos(angle) * speed,
                math.sin(angle) * speed - 100,
                0.7,
                (180, 80, 20),
                size=random.randint(4, 8),
                kind="square"
            ))

    def add_sparkle(self, wx: float, wy: float):
        """Heart collection sparkle."""
        for i in range(8):
            angle = i * math.pi * 2 / 8
            speed = random.uniform(60, 140)
            col   = (
                random.randint(200, 255),
                random.randint(50, 200),
                random.randint(100, 255)
            )
            self._particles.append(_Particle(
                wx, wy,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                0.5, col, size=4, kind="circle"
            ))

    def add_stomp_puff(self, wx: float, wy: float):
        for _ in range(4):
            self._particles.append(_Particle(
                wx + random.randint(-8, 8),
                wy,
                random.uniform(-40, 40),
                random.uniform(-60, -20),
                0.4,
                (200, 200, 200),
                size=6, kind="circle"
            ))

    def add_star_trail(self, wx: float, wy: float):
        col = (255, random.randint(180, 255), 0)
        self._particles.append(_Particle(
            wx + random.randint(-8, 8),
            wy + random.randint(-8, 8),
            random.uniform(-20, 20),
            random.uniform(-20, 20),
            0.25, col, size=3, kind="circle"
        ))

    # ── Update / Draw ─────────────────────────────────────────────────────────
    def update(self, dt: float):
        alive = []
        for p in self._particles:
            p.x    += p.vx * dt
            p.y    += p.vy * dt
            p.vy   += S.GRAVITY * 0.3 * dt
            p.life -= dt
            if p.life > 0:
                alive.append(p)
        self._particles = alive

    def draw(self, screen: pygame.Surface, camera_x: float):
        for p in self._particles:
            alpha = max(0, p.life / p.max_life)
            col   = tuple(int(c * alpha) for c in p.color)
            sx    = int(p.x - camera_x)
            sy    = int(p.y)

            if sx < -32 or sx > S.SCREEN_WIDTH + 32:
                continue

            if p.kind == "text" and p.font and p.text:
                surf = p.font.render(p.text, True, col)
                screen.blit(surf, (sx - surf.get_width()//2, sy))
            elif p.kind == "circle":
                r = max(1, int(p.size * alpha))
                pygame.draw.circle(screen, col, (sx, sy), r)
            else:
                sz = max(1, int(p.size * alpha))
                pygame.draw.rect(screen, col, (sx - sz//2, sy - sz//2, sz, sz))
