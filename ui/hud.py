"""
ui/hud.py — HUD: controls hint + animated score display.
"""
import pygame
import settings as S


class HUD:
    CONTROLS = "Auto-runs right  |  SHIFT: Sprint  |  LEFT: Back  |  SPACE: Jump (hold=higher)  |  F/Z: Fireball  |  ESC: Quit"

    def __init__(self):
        self._font_small = None
        self._displayed_score = 0
        self._target_score    = 0

    def _get_font(self):
        if self._font_small is None:
            # Try a pixel-style font, fall back to system font
            try:
                self._font_small = pygame.font.SysFont("Courier New", 15, bold=True)
            except Exception:
                self._font_small = pygame.font.Font(None, 16)
        return self._font_small

    def update(self, dt: float, score: int):
        self._target_score = score
        # Tick displayed score toward target
        diff = self._target_score - self._displayed_score
        if diff > 0:
            step = max(1, int(diff * 8 * dt))
            self._displayed_score = min(self._displayed_score + step, self._target_score)

    def draw(self, screen: pygame.Surface, score: int):
        font = self._get_font()
        text = f"{self.CONTROLS}    SCORE: {self._displayed_score}"

        # Shadow
        shadow_surf = font.render(text, True, S.BLACK)
        screen.blit(shadow_surf, (11, 11))

        # Main text
        main_surf = font.render(text, True, S.WHITE)
        screen.blit(main_surf, (10, 10))
