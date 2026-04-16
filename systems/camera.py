"""Camera — horizontal scroll only."""
import settings as S


class Camera:
    def __init__(self, screen_width: int):
        self.x = 0.0
        self._sw = screen_width

    def update(self, mario_world_x: float):
        target = mario_world_x - self._sw * S.CAMERA_OFFSET
        self.x = max(0.0, target)

    def to_screen(self, world_x: float) -> float:
        return world_x - self.x
