"""
entities/koopa.py — Koopa Troopa (green & red variants).
"""
import pygame
import settings as S
from systems.physics import resolve_tile_collisions


class Koopa:
    WALK   = "walk"
    SHELL  = "shell"       # stationary shell
    SLIDE  = "slide"       # sliding shell

    def __init__(self, world_x, world_y, sprites, red=False):
        self.world_x   = float(world_x)
        self.world_y   = float(world_y) - S.TILE_SIZE  # koopa is 2 tiles tall
        self.vel_x     = -S.KOOPA_SPEED
        self.vel_y     = 0.0
        self.on_ground = False
        self.sprites   = sprites
        self.red       = red
        self.state     = self.WALK
        self.dead      = False
        self._facing   = -1

        self._anim_timer = 0.0
        self._anim_frame = 0

        ts = S.TILE_SIZE
        self.rect = pygame.Rect(int(world_x), int(world_y) - ts, ts, ts * 2)

    def update(self, dt: float, tiles: list) -> int:
        if self.dead:
            return 0

        if self.state == self.WALK:
            self.vel_y += S.GRAVITY * dt
            self.vel_y  = min(self.vel_y, 600)
            self.world_x += self.vel_x * dt
            self.world_y += self.vel_y * dt
            self.rect.x = int(self.world_x)
            self.rect.y = int(self.world_y)
            resolve_tile_collisions(self, tiles)
            self.world_x = float(self.rect.x)
            self.world_y = float(self.rect.y)

            # Red koopa turns at ledge edges
            if self.red and self.on_ground and self.vel_x != 0:
                direction = 1 if self.vel_x > 0 else -1
                next_x = self.world_x + direction * S.TILE_SIZE
                probe  = pygame.Rect(int(next_x), int(self.world_y) + self.rect.height, S.TILE_SIZE, 2)
                has_floor = any(probe.colliderect(t.rect) for t in tiles if t.solid)
                if not has_floor:
                    self.vel_x = -self.vel_x

        elif self.state in (self.SHELL, self.SLIDE):
            if self.state == self.SLIDE:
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

        if self.vel_x != 0:
            self._facing = 1 if self.vel_x > 0 else -1

        return 0

    def check_mario_collision(self, mario) -> int:
        if self.dead:
            return 0

        mr = mario.rect
        kr = self.rect
        if not mr.colliderect(kr):
            return 0

        stomp_overlap = mr.bottom - kr.top

        if self.state == self.WALK:
            if mario.vel_y > 0 and stomp_overlap < 20 and mr.bottom <= kr.centery:
                # First stomp: become shell
                self.state = self.SHELL
                self.vel_x = 0
                self.vel_y = 0
                self.rect.height = S.TILE_SIZE
                self.world_y += S.TILE_SIZE
                self.rect.y = int(self.world_y)
                mario.do_stomp()
                return S.SCORE_KOOPA_STOMP
            else:
                mario.take_damage()
                return 0

        elif self.state == self.SHELL:
            # Kick the shell
            self.state  = self.SLIDE
            dir_kick    = 1 if mario.world_x < self.world_x else -1
            self.vel_x  = S.SHELL_SPEED * dir_kick
            mario.do_stomp()
            return 0

        elif self.state == self.SLIDE:
            if mario.vel_y > 0 and stomp_overlap < 12:
                # Stop the shell
                self.state = self.SHELL
                self.vel_x = 0
                mario.do_stomp()
                return S.SCORE_KOOPA_STOMP
            else:
                mario.take_damage()
                return 0

        return 0

    def check_fireball(self, fb) -> int:
        if self.dead or self.state in (self.SHELL, self.SLIDE):
            return 0
        if self.rect.colliderect(fb.rect):
            fb.dead  = True
            self.dead = True
            return S.SCORE_FIREBALL_KILL
        return 0

    def check_shell_hit(self, other) -> bool:
        """Returns True if this (sliding) shell killed 'other' enemy."""
        if self.state != self.SLIDE:
            return False
        if self.rect.colliderect(other.rect):
            other.dead = True
            return True
        return False

    def reverse(self):
        self.vel_x = -self.vel_x

    def draw(self, screen: pygame.Surface, camera_x: float):
        sx = int(self.world_x - camera_x)
        sy = int(self.world_y)
        if sx > S.SCREEN_WIDTH + 64 or sx < -64:
            return

        prefix = "koopa_r" if self.red else "koopa"

        if self.state == self.WALK:
            key = f"{prefix}_walk{self._anim_frame + 1}"
            surf = self.sprites.get(key) or self.sprites.get("koopa_walk1")
        elif self.state == self.SLIDE:
            surf = self.sprites.get("koopa_shell_moving")
        else:
            surf = self.sprites.get("koopa_shell")

        if surf:
            if self._facing == -1 and self.state == self.WALK:
                surf = pygame.transform.flip(surf, True, False)
            screen.blit(surf, (sx, sy))
