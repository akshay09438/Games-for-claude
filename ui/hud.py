"""
ui/hud.py — HUD: lives, score, distance, and controls hint.
"""
import pygame
import settings as S

CONTROLS = "SHIFT=Sprint  LEFT=Back  SPACE=Jump  F/Z=Fire  ESC=Quit"


class HUD:
    def __init__(self):
        self._font_small      = None
        self._font_big        = None
        self._displayed_score = 0
        self._target_score    = 0
        self._cached_shadow   = None
        self._cached_main     = None
        self._last_key        = None

    def _get_font(self):
        if self._font_small is None:
            try:
                self._font_small = pygame.font.SysFont("Courier New", 15, bold=True)
            except Exception:
                self._font_small = pygame.font.Font(None, 16)
        return self._font_small

    def _get_big_font(self):
        if self._font_big is None:
            try:
                self._font_big = pygame.font.SysFont("Courier New", 72, bold=True)
            except Exception:
                self._font_big = pygame.font.Font(None, 80)
        return self._font_big

    def update(self, dt: float, score: int):
        self._target_score = score
        diff = self._target_score - self._displayed_score
        if diff > 0:
            step = max(1, int(diff * 8 * dt))
            self._displayed_score = min(self._displayed_score + step, self._target_score)

    def draw(self, screen: pygame.Surface, score: int, lives: int, distance_px: float):
        font = self._get_font()
        dist_m = int(distance_px / 100)
        key = (self._displayed_score, lives, dist_m)
        if key != self._last_key:
            filled = "♥" * lives
            empty  = "-" * max(0, S.INITIAL_LIVES - lives)
            text = f"[{filled}{empty}]  SCORE {self._displayed_score}  DIST {dist_m}m  |  {CONTROLS}"
            self._cached_shadow = font.render(text, True, S.BLACK)
            self._cached_main   = font.render(text, True, S.WHITE)
            self._last_key = key
        if self._cached_shadow:
            screen.blit(self._cached_shadow, (11, 11))
            screen.blit(self._cached_main,   (10, 10))

    def draw_game_over(self, screen: pygame.Surface, high_score: int, countdown: float):
        big  = self._get_big_font()
        small = self._get_font()
        cx = S.SCREEN_WIDTH  // 2
        cy = S.SCREEN_HEIGHT // 2

        # Semi-transparent dark panel
        panel = pygame.Surface((600, 220))
        panel.set_alpha(180)
        panel.fill((0, 0, 0))
        screen.blit(panel, (cx - 300, cy - 110))

        # GAME OVER
        go_surf = big.render("GAME  OVER", True, (220, 50, 50))
        screen.blit(go_surf, (cx - go_surf.get_width() // 2, cy - 90))

        # High score
        hs_surf = small.render(f"HIGH SCORE: {high_score}", True, S.WHITE)
        screen.blit(hs_surf, (cx - hs_surf.get_width() // 2, cy + 20))

        # Countdown
        secs = max(0, int(countdown) + 1)
        cd_surf = small.render(f"Restarting in {secs}...", True, (180, 180, 180))
        screen.blit(cd_surf, (cx - cd_surf.get_width() // 2, cy + 50))
