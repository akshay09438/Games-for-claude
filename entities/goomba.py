"""
entities/goomba.py — Goomba enemy.
"""
import pygame
import settings as S
from systems.physics import resolve_tile_collisions


class Goomba:
    def __init__(self, world_x, world_y, sprites):
        self.world_x   = float(world_x)
        self.world_y   = float(world_y)
        self.vel_x     = -S.GOOMBA_SPEED
        self.vel_y     = 0.0
        self.on_ground = False
        self.sprites   = sprites
        self.dead      = False
        self._squished = False
        self._squish_timer = 0.0

        self._anim_timer = 0.0
        self._anim_frame = 0
        self.facing = -1   # -1=left, 1=right
        self._was_moving = True

        ts = S.TILE_SIZE
        self.rect = pygame.Rect(int(world_x), int(world_y), ts, ts)

    def update(self, dt: float, tiles: list) -> int:
        """Returns score points earned this frame."""
        if self._squished:
            self._squish_timer -= dt
            if self._squish_timer <= 0:
                self.dead = True
            return 0

        # Gravity + movement
        self.vel_y += S.GRAVITY * dt
        self.vel_y  = min(self.vel_y, 600)
        self.world_x += self.vel_x * dt
        self.world_y += self.vel_y * dt

        self.rect.x = int(self.world_x)
        self.rect.y = int(self.world_y)
        resolve_tile_collisions(self, tiles)
        self.world_x = float(self.rect.x)
        self.world_y = float(self.rect.y)

        # Animation
        self._anim_timer += dt
        if self._anim_timer >= 0.15:
            self._anim_timer = 0.0
            self._anim_frame = (self._anim_frame + 1) % 2

        self._was_moving = (self.vel_x != 0)
        return 0

    def check_mario_collision(self, mario) -> int:
        """Check stomp / side collision with Mario. Returns score."""
        if self.dead or self._squished:
            return 0

        mr = mario.rect
        gr = self.rect
        if not mr.colliderect(gr):
            return 0

        # Stomp check: Mario coming down onto top of goomba
        stomp_overlap = mr.bottom - gr.top
        if mario.vel_y > 0 and stomp_overlap < 16 and mr.bottom <= gr.centery:
            self._squish()
            mario.do_stomp()
            return S.SCORE_GOOMBA_STOMP

        # Side / bottom hit
        mario.take_damage()
        return 0

    def _squish(self):
        self._squished = True
        self._squish_timer = 0.5
        self.vel_x = 0
        self.vel_y = 0
        self.rect.height = S.TILE_SIZE // 2
        from systems.sound import sounds
        sounds.play("stomp")

    def check_fireball(self, fb) -> int:
        if self.dead or self._squished:
            return 0
        if self.rect.colliderect(fb.rect):
            fb.dead = True
            self._squished = True
            self._squish_timer = 0.3
            return S.SCORE_FIREBALL_KILL
        return 0

    def reverse(self):
        self.vel_x = -self.vel_x
        self.facing = 1 if self.vel_x > 0 else -1

    def draw(self, screen: pygame.Surface, camera_x: float):
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx > S.SCREEN_WIDTH + 64 or sx < -64:
            return

        if self._squished:
            surf = self.sprites.get("goomba_squish")
            if surf:
                screen.blit(surf, (sx, sy + S.TILE_SIZE // 2))
        else:
            key = f"goomba_walk{self._anim_frame + 1}"
            surf = self.sprites.get(key)
            if surf:
                screen.blit(surf, (sx, sy))
