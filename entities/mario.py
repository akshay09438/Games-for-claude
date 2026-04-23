"""
entities/mario.py — The player character.
"""
import pygame
import settings as S
from systems.physics import resolve_tile_collisions

# States
IDLE   = "idle"
WALK   = "walk"
RUN    = "run"
JUMP   = "jump"
FALL   = "fall"
STOMP  = "stomp"
DEAD   = "dead"

# Forms
SMALL  = "small"
BIG    = "big"
FIRE   = "fire"


class Mario:
    def __init__(self, world_x, world_y, sprites, particles):
        self.world_x   = float(world_x)
        self.world_y   = float(world_y)
        self.vel_x     = 0.0
        self.vel_y     = 0.0
        self.on_ground = False
        self.facing    = 1    # 1=right, -1=left
        self.state     = IDLE
        self.form      = BIG    # start as Big Mario — more resilient
        self.sprites   = sprites
        self.particles = particles

        self.dead       = False
        self._dead_timer = 0.0

        # Form timers
        self.invincible      = False
        self.invincible_timer = 0.0
        self.flash_timer      = 0.0

        # Jump hold
        self._jump_held       = False
        self._jump_held_timer = 0.0
        self._max_jump_hold   = 0.20   # max hold window for variable jump

        # Stomp bounce state
        self._stomp_timer = 0.0

        # Auto-jump: gives full held-gravity even without SPACE pressed
        self._auto_jump_hold = False
        self._auto_jump_cd = 0.0   # cooldown prevents chain auto-jumps after landing

        # Animation
        self._anim_timer = 0.0
        self._anim_frame = 0

        # Score accumulated this frame
        self._score_delta = 0

        # Fireballs
        self._fb_cooldown = 0.0
        self._fireballs   = []  # managed externally by level/game

        self._update_rect()

    # ── Rect ──────────────────────────────────────────────────────────────────
    def _update_rect(self):
        if self.form == SMALL:
            w, h = S.TILE_SIZE, S.TILE_SIZE
        else:
            w, h = S.TILE_SIZE, S.TILE_SIZE * 2   # Big/Fire = 2 tiles tall
        self.rect = pygame.Rect(int(self.world_x), int(self.world_y), w, h)

    # ── Public helpers ────────────────────────────────────────────────────────
    def add_score(self, pts: int):
        self._score_delta += pts

    def grow(self):
        if self.form == SMALL:
            self.form = BIG
            self.world_y -= S.TILE_SIZE // 2
            self._update_rect()
            from systems.sound import sounds
            sounds.play("grow")

    def become_fire(self):
        if self.form != FIRE:
            if self.form == SMALL:
                self.world_y -= S.TILE_SIZE   # fire is same height as big
            self.form = FIRE
            self._update_rect()
            self.invincible = True
            self.invincible_timer = 2.0
            self.flash_timer = 0.1

    def become_invincible(self):
        self.invincible = True
        self.invincible_timer = S.STAR_DURATION

    def get_fireballs(self):
        return self._fireballs

    # ── Stomp callback ────────────────────────────────────────────────────────
    def do_stomp(self):
        self.vel_y = S.STOMP_BOUNCE
        self.state = STOMP
        self._stomp_timer = 0.15

    # ── Update ────────────────────────────────────────────────────────────────
    def update(self, dt: float, keys, tiles: list) -> int:
        self._score_delta = 0
        self._fb_cooldown   = max(0.0, self._fb_cooldown - dt)
        self._auto_jump_cd  = max(0.0, self._auto_jump_cd - dt)
        if self.dead:
            self._dead_update(dt)
            return 0

        self._input(dt, keys)
        self._apply_gravity(dt, keys)
        pre_vx = self.vel_x   # save before collision
        self._update_rect()
        resolve_tile_collisions(self, tiles)
        self._update_rect()

        # Auto-jump: only fires when Mario physically ran into a wall this frame.
        # pre_vx was fast; after collision physics zeroed vel_x → jump over it.
        if (pre_vx > 30 and self.vel_x < 10
                and self.on_ground and not self._jump_held
                and self._auto_jump_cd <= 0.0):
            self.vel_y = S.JUMP_VELOCITY
            self._jump_held = True
            self._auto_jump_hold = True
            self._jump_held_timer = 0.0
            self.on_ground = False
            self._auto_jump_cd = 0.4

        self._animate(dt, keys)
        self._update_invincibility(dt)
        self._update_stomp_timer(dt)
        self._update_fireballs(dt, tiles)

        return self._score_delta

    def _dead_update(self, dt):
        # Float up then fall off screen (classic death animation)
        self._dead_timer += dt
        if self._dead_timer < 0.5:
            self.world_y -= 300 * dt
        else:
            self.world_y += S.GRAVITY * 0.3 * dt

    def _input(self, dt: float, keys):
        # ── AUTO-RUNNER: Mario always moves right ─────────────────────────────
        # SHIFT = sprint,  LEFT arrow = slow/reverse,  RIGHT arrow = same as default
        running = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        left    = keys[pygame.K_LEFT]
        jump    = keys[pygame.K_SPACE]
        fire    = keys[pygame.K_f] or keys[pygame.K_z]

        if left:
            # Brake / reverse — smooth deceleration then move left
            self.vel_x -= S.WALK_ACCEL * 1.5 * dt
            self.vel_x = max(self.vel_x, -S.MAX_WALK_SPEED * 0.6)
            self.facing = -1 if self.vel_x < -10 else 1
        else:
            # Auto-run right; SHIFT = sprint
            target = S.MAX_RUN_SPEED if running else S.MAX_WALK_SPEED
            # Smooth acceleration from any speed back to target
            self.vel_x += S.WALK_ACCEL * dt
            self.vel_x = min(self.vel_x, target)
            self.facing = 1

        # ── Jump ──────────────────────────────────────────────────────────────
        if jump and self.on_ground and not self._jump_held:
            self.vel_y = S.JUMP_VELOCITY
            self._jump_held = True
            self._jump_held_timer = 0.0
            self.on_ground = False
            from systems.sound import sounds
            sounds.play("jump")

        if self._jump_held and self.vel_y < 0 and (jump or self._auto_jump_hold):
            self._jump_held_timer += dt   # gravity reduced in _apply_gravity

        if not jump and not self._auto_jump_hold:
            # Short-hop: bleed off upward momentum so a brief tap gives a small jump
            if self._jump_held and self.vel_y < 0:
                self.vel_y = max(self.vel_y, S.MIN_JUMP_VELOCITY)
            self._jump_held = False

        # ── Fireball — always allowed (no form restriction) ───────────────────
        if fire and self._fb_cooldown <= 0 and len(self._fireballs) < 2:
            from entities.fireball import Fireball
            spawn_x = self.world_x + (S.TILE_SIZE if self.facing == 1 else 0)
            spawn_y = self.world_y + S.TILE_SIZE // 2
            self._fireballs.append(
                Fireball(spawn_x, spawn_y, self.facing, self.sprites)
            )
            self._fb_cooldown = 0.30
            from systems.sound import sounds
            sounds.play("fireball")

    def _apply_gravity(self, dt: float, keys):
        jump = keys[pygame.K_SPACE]
        # Reduced gravity while rising and holding jump OR during auto-jump
        if (self._jump_held and (jump or self._auto_jump_hold)
                and self.vel_y < 0 and self._jump_held_timer < self._max_jump_hold):
            g = S.HOLD_JUMP_GRAVITY
        else:
            g = S.GRAVITY
        # Clear auto-jump boost once we start falling
        if self.vel_y >= 0:
            self._auto_jump_hold = False
        self.vel_y += g * dt
        self.vel_y  = min(self.vel_y, 800)   # terminal velocity

        self.world_x += self.vel_x * dt
        self.world_y += self.vel_y * dt

    def _update_stomp_timer(self, dt):
        if self._stomp_timer > 0:
            self._stomp_timer -= dt

    def _update_invincibility(self, dt):
        if self.invincible:
            self.invincible_timer -= dt
            self.flash_timer      -= dt
            if self.invincible_timer <= 0:
                self.invincible = False
                self.invincible_timer = 0
            if self.flash_timer <= 0:
                self.flash_timer = 0.1

    def _update_fireballs(self, dt, tiles):
        for fb in self._fireballs[:]:
            fb.update(dt, tiles)
            if fb.dead:
                self._fireballs.remove(fb)

    def _animate(self, dt, keys):
        running = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]

        if not self.on_ground:
            if self.vel_y < 0:
                self.state = JUMP
            else:
                self.state = FALL
        elif self._stomp_timer > 0:
            self.state = STOMP
        elif abs(self.vel_x) > 5:
            self.state = RUN if running else WALK
        else:
            self.state = IDLE

        speed = abs(self.vel_x)
        if speed > S.MAX_WALK_SPEED * 0.8:
            frame_dur = 0.08
        elif speed > 10:
            frame_dur = 0.12
        else:
            frame_dur = 0.15

        self._anim_timer += dt
        if self._anim_timer >= frame_dur:
            self._anim_timer = 0.0
            self._anim_frame = (self._anim_frame + 1) % 3

    def _get_sprite_key(self) -> str:
        prefix = {SMALL: "mario", BIG: "mario_big", FIRE: "mario_fire"}[self.form]

        if self.dead:
            return f"{prefix}_dead"

        state_map = {
            IDLE:  "idle",
            WALK:  f"walk{(self._anim_frame % 3) + 1}",
            RUN:   f"run{(self._anim_frame % 2) + 1}",
            JUMP:  "jump",
            FALL:  "jump",
            STOMP: "jump",
        }
        suffix = state_map.get(self.state, "idle")
        return f"{prefix}_{suffix}"

    # ── Draw ──────────────────────────────────────────────────────────────────
    def draw(self, screen: pygame.Surface, camera_x: float):
        # Invincibility flash
        if self.invincible and int(self.flash_timer * 10) % 2 == 0:
            return

        key = self._get_sprite_key()
        if self.facing == -1 and not key.endswith("_left"):
            key = key + "_left"

        surf = self.sprites.get(key) or self.sprites.get("mario_idle")
        if surf is None:
            return

        sx = int(self.world_x - camera_x)
        # BOTTOM-ANCHOR: align sprite bottom to rect bottom so Mario stands on ground
        sy = int(self.world_y) + self.rect.height - surf.get_height()
        screen.blit(surf, (sx, sy))

        # Draw fireballs
        for fb in self._fireballs:
            fb.draw(screen, camera_x)

    # ── Damage ────────────────────────────────────────────────────────────────
    def take_damage(self):
        if self.invincible:
            return
        if self.form in (BIG, FIRE):
            self.form = SMALL
            self._update_rect()
            self.invincible = True
            self.invincible_timer = 3.0   # 3-second grace period after shrink
            self.flash_timer = 0.1
        else:
            self.dead = True
            self.vel_y = -400
            self._dead_timer = 0.0
            from systems.sound import sounds
            sounds.play("death")

    def respawn(self, world_x: float, world_y: float):
        """Reset Mario to a safe position after dying."""
        self.world_x   = world_x
        self.world_y   = world_y
        self.vel_x     = 0.0
        self.vel_y     = 0.0
        self.on_ground = False
        self.facing    = 1
        self.state     = IDLE
        self.form      = BIG    # always respawn as Big
        self.dead      = False
        self._dead_timer = 0.0
        self.invincible = True
        self.invincible_timer = 3.0   # 3s grace on respawn
        self.flash_timer = 0.1
        self._jump_held = False
        self._jump_held_timer = 0.0
        self._auto_jump_hold = False
        self._auto_jump_cd = 0.0
        self._fireballs.clear()
        self._update_rect()
