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
from world.level      import Level
from entities.mario   import Mario
from entities.heart   import Heart
from ui.hud           import HUD


class Game:
    def __init__(self):
        # ── Display ──────────────────────────────────────────────────────────
        info = pygame.display.Info()
        w, h = info.current_w, info.current_h
        # Use actual monitor size so the overlay covers the whole screen
        self.screen = pygame.display.set_mode(
            (w, h),
            pygame.NOFRAME
        )
        S.SCREEN_WIDTH  = w
        S.SCREEN_HEIGHT = h
        S.GROUND_Y      = h - S.TILE_SIZE * 2

        # Transparent, always-on-top, no taskbar icon
        window_manager.setup(S.CHROMA_KEY)

        self.clock   = pygame.time.Clock()
        self.running = True

        # ── Assets ───────────────────────────────────────────────────────────
        self.sprites = build_sprites()

        # ── Systems ──────────────────────────────────────────────────────────
        self.camera    = Camera(w)
        self.particles = ParticleSystem()

        # ── World ────────────────────────────────────────────────────────────
        self.level = Level(self.sprites, self.particles)
        self.level.generate_initial(w)

        # ── Player ───────────────────────────────────────────────────────────
        self.mario = Mario(
            world_x = w * 0.35,
            world_y = S.GROUND_Y - S.TILE_SIZE * 2,  # Big Mario = 2 tiles tall
            sprites = self.sprites,
            particles = self.particles,
        )

        # ── UI ───────────────────────────────────────────────────────────────
        self.hud = HUD()

        # ── Hearts (falling collectibles) ────────────────────────────────────
        self.hearts: list[Heart] = []
        self.heart_timer = 0.0
        self.heart_interval = 1.5   # seconds between new hearts

        # ── Score ────────────────────────────────────────────────────────────
        self.score = self._load_high_score()
        self.high_score = self.score

        # ── Respawn ───────────────────────────────────────────────────────────
        self._respawn_timer = 0.0
        self._respawn_delay = 2.0   # seconds after death before respawn
        self._spawn_x = w * 0.35
        self._spawn_y = S.GROUND_Y - S.TILE_SIZE * 2  # Big Mario = 2 tiles tall

    # ── Main loop ─────────────────────────────────────────────────────────────
    def run(self):
        while self.running:
            dt = min(self.clock.tick(S.FPS) / 1000.0, 0.05)  # cap at 50 ms

            self._handle_events()
            self._update(dt)
            self._draw()

            window_manager.enforce_topmost()
            pygame.display.update()

        self._save_high_score()

    # ── Events ────────────────────────────────────────────────────────────────
    def _handle_events(self):
        # Drain pygame event queue (keeps SDL happy)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

        # ESC via OS-level key state — works even without window focus
        if window_manager.get_key_state(window_manager.VK_ESCAPE):
            self.running = False

    # ── Update ────────────────────────────────────────────────────────────────
    def _update(self, dt: float):
        # Build a key-state dict using GetAsyncKeyState (no focus needed)
        keys = _AsyncKeys()

        # Mario
        points = self.mario.update(dt, keys, self.level.get_all_tiles())
        self.score += points

        # Respawn after death
        if self.mario.dead:
            self._respawn_timer += dt
            if self._respawn_timer >= self._respawn_delay:
                self._respawn_timer = 0.0
                # Respawn at current camera center so Mario is always visible
                respawn_x = self.camera.x + S.SCREEN_WIDTH * 0.35
                self.mario.respawn(respawn_x, self._spawn_y)

        # Camera follows Mario
        self.camera.update(self.mario.world_x)

        # Level (chunks + enemies)
        enemy_points = self.level.update(dt, self.mario, self.camera.x)
        self.score += enemy_points

        # Hearts
        self.heart_timer += dt
        if self.heart_timer >= self.heart_interval:
            self.heart_timer = 0.0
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
        # CRITICAL: fill with chroma key first (makes background transparent)
        self.screen.fill(S.CHROMA_KEY)

        cx = self.camera.x

        # World (tiles, blocks, pipes, clouds)
        self.level.draw(self.screen, cx)

        # Enemies
        # (drawn inside level.draw)

        # Hearts
        for h in self.hearts:
            h.draw(self.screen, cx)

        # Mario
        self.mario.draw(self.screen, cx)

        # Particles
        self.particles.draw(self.screen, cx)

        # HUD
        self.hud.draw(self.screen, self.score)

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
