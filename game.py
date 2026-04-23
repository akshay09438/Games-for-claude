"""
game.py — Main game loop and top-level coordinator.
"""
import pygame
import random

import settings as S
import window_manager

# Maps pygame key constants → Win32 Virtual Key codes
_PYGAME_TO_VK = {
    pygame.K_LEFT:   0x25,
    pygame.K_RIGHT:  0x27,
    pygame.K_UP:     0x26,
    pygame.K_DOWN:   0x28,
    pygame.K_SPACE:  0x20,
    pygame.K_LSHIFT: 0x10,
    pygame.K_RSHIFT: 0x10,
    pygame.K_f:      0x46,
    pygame.K_z:      0x5A,
    pygame.K_ESCAPE: 0x1B,
}

class _AsyncKeys:
    """Drop-in replacement for pygame.key.get_pressed() that works without focus."""
    def __getitem__(self, pg_key: int) -> bool:
        vk = _PYGAME_TO_VK.get(pg_key)
        if vk is None:
            return False
        return window_manager.get_key_state(vk)

from generate_sprites import build_sprites
from systems.camera   import Camera
from systems.particle import ParticleSystem
from systems.sound    import sounds   # noqa — initialises mixer as side-effect
from world.level      import Level
from entities.mario   import Mario
from entities.heart   import Heart
from ui.hud           import HUD

_GAME_OVER_DURATION = 3.5   # seconds before auto-restart


class Game:
    def __init__(self):
        # ── Display ──────────────────────────────────────────────────────────
        info = pygame.display.Info()
        w, h = info.current_w, info.current_h
        self.screen = pygame.display.set_mode((w, h), pygame.NOFRAME)
        S.SCREEN_WIDTH  = w
        S.SCREEN_HEIGHT = h
        S.GROUND_Y      = h - S.TILE_SIZE * 2

        window_manager.setup(S.CHROMA_KEY)

        self.clock   = pygame.time.Clock()
        self.running = True

        # ── Assets (built once, reused across restarts) ───────────────────────
        self.sprites = build_sprites()

        # ── HUD (persists across restarts so font cache is warm) ─────────────
        self.hud = HUD()

        # ── Persistent records ────────────────────────────────────────────────
        self.high_score = self._load_high_score()

        # ── Start first round ─────────────────────────────────────────────────
        self._reset()

    # ── Reset — wipes everything except sprites, hud, high_score ─────────────
    def _reset(self):
        S.MAX_WALK_SPEED = S.BASE_WALK_SPEED
        S.MAX_RUN_SPEED  = S.BASE_RUN_SPEED

        self.camera    = Camera(S.SCREEN_WIDTH)
        self.particles = ParticleSystem()
        self.level     = Level(self.sprites, self.particles)
        self.level.generate_initial(S.SCREEN_WIDTH)

        spawn_x = S.SCREEN_WIDTH * 0.35
        spawn_y = S.GROUND_Y - S.TILE_SIZE * 2 + 2
        self.mario = Mario(
            world_x   = spawn_x,
            world_y   = spawn_y,
            sprites   = self.sprites,
            particles = self.particles,
        )

        self.hearts: list[Heart] = []
        self.heart_timer    = 0.0
        self.heart_interval = 1.5

        self.score          = 0
        self.lives          = S.INITIAL_LIVES

        self._spawn_y       = spawn_y
        self._respawn_timer = 0.0
        self._respawn_delay = 2.0

        self._state             = "play"   # "play" | "game_over"
        self._game_over_timer   = 0.0

    # ── Main loop ─────────────────────────────────────────────────────────────
    def run(self):
        while self.running:
            dt = min(self.clock.tick(S.FPS) / 1000.0, 0.05)

            self._handle_events()
            self._update(dt)
            self._draw()

            window_manager.enforce_topmost()
            pygame.display.update()

        self._save_high_score()

    # ── Events ────────────────────────────────────────────────────────────────
    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

        if window_manager.get_key_state(window_manager.VK_ESCAPE):
            self.running = False

    # ── Update ────────────────────────────────────────────────────────────────
    def _update(self, dt: float):
        if self._state == "game_over":
            self._game_over_timer += dt
            if self._game_over_timer >= _GAME_OVER_DURATION:
                self._save_high_score()
                self._reset()
            return

        keys = _AsyncKeys()

        # Difficulty speed scaling — bonus grows every 4000px of camera travel
        bonus = min(120, int(self.camera.x / 4000) * 20)
        S.MAX_WALK_SPEED = S.BASE_WALK_SPEED + bonus
        S.MAX_RUN_SPEED  = S.BASE_RUN_SPEED  + bonus

        # Mario update
        points = self.mario.update(dt, keys, self.level.get_nearby_tiles(self.mario.world_x))
        self.score += points

        # Pit death — Mario fell below screen
        if not self.mario.dead and self.mario.world_y > S.SCREEN_HEIGHT + 50:
            self.mario.dead       = True
            self.mario.vel_y      = 0
            self.mario._dead_timer = 0.0

        # Respawn / lives logic
        if self.mario.dead:
            self._respawn_timer += dt
            if self._respawn_timer >= self._respawn_delay:
                self._respawn_timer = 0.0
                if self.lives > 0:
                    self.lives -= 1
                    raw_x = self.camera.x + S.SCREEN_WIDTH * 0.35
                    nearby = self.level.get_nearby_tiles(raw_x, margin=15)
                    ground = [t for t in nearby if t.kind == "ground" and t.solid]
                    if ground:
                        respawn_x = min(ground, key=lambda t: abs(t.world_x - raw_x)).world_x
                    else:
                        respawn_x = raw_x
                    self.mario.respawn(respawn_x, S.GROUND_Y - S.TILE_SIZE * 2 + 2)
                else:
                    # No lives left — game over
                    if self.score > self.high_score:
                        self.high_score = self.score
                    self._state           = "game_over"
                    self._game_over_timer = 0.0

        # Camera
        self.camera.update(self.mario.world_x)

        # Level
        enemy_points = self.level.update(dt, self.mario, self.camera.x)
        self.score  += enemy_points

        # Hearts
        self.heart_timer += dt
        if self.heart_timer >= self.heart_interval:
            self.heart_timer    = 0.0
            self.heart_interval = random.uniform(0.8, 2.5)
            sx = random.randint(0, S.SCREEN_WIDTH)
            wx = sx + self.camera.x
            self.hearts.append(Heart(wx, -20, self.sprites))

        for h in self.hearts[:]:
            pts = h.update(dt, self.mario)
            self.score += pts
            if h.dead:
                self.hearts.remove(h)

        # Particles
        self.particles.update(dt)

        # HUD score tick
        self.hud.update(dt, self.score)
        if self.score > self.high_score:
            self.high_score = self.score

    # ── Draw ──────────────────────────────────────────────────────────────────
    def _draw(self):
        self.screen.fill(S.CHROMA_KEY)

        cx = self.camera.x

        self.level.draw(self.screen, cx)

        for h in self.hearts:
            h.draw(self.screen, cx)

        self.mario.draw(self.screen, cx)

        self.particles.draw(self.screen, cx)

        self.hud.draw(self.screen, self.score, self.lives, self.camera.x)

        if self._state == "game_over":
            remaining = max(0.0, _GAME_OVER_DURATION - self._game_over_timer)
            self.hud.draw_game_over(self.screen, self.high_score, remaining)

    # ── Persistence ───────────────────────────────────────────────────────────
    def _load_high_score(self) -> int:
        try:
            return int(S.HIGH_SCORE_FILE.read_text().strip())
        except Exception:
            return 0

    def _save_high_score(self):
        try:
            S.HIGH_SCORE_FILE.write_text(str(self.high_score))
        except Exception:
            pass
