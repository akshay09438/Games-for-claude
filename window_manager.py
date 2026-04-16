"""
window_manager.py — OS-specific transparent always-on-top window.

Windows:  ctypes + Win32 API (no pywin32 required).
macOS:    pyobjc AppKit (stub — untested, included for completeness).
"""
import sys
import pygame


# ── Windows ───────────────────────────────────────────────────────────────────
if sys.platform == "win32":
    import ctypes
    import ctypes.wintypes as wt

    user32 = ctypes.windll.user32
    gdi32  = ctypes.windll.gdi32

    GWL_EXSTYLE        = -20
    WS_EX_LAYERED      = 0x00080000
    WS_EX_TRANSPARENT  = 0x00000020
    WS_EX_TOOLWINDOW   = 0x00000080   # hides from Alt-Tab / taskbar
    WS_EX_TOPMOST_FLAG = 0x00000008   # note: set via SetWindowPos, not SetWindowLong
    LWA_COLORKEY       = 0x00000001
    HWND_TOPMOST       = -1
    SWP_NOMOVE         = 0x0002
    SWP_NOSIZE         = 0x0001
    SWP_NOACTIVATE     = 0x0010
    SWP_SHOWWINDOW     = 0x0040

    _hwnd = None   # cached handle

    def _get_hwnd() -> int:
        info = pygame.display.get_wm_info()
        return info["window"]

    def setup(chroma_key: tuple):
        """
        Make the pygame window transparent via chroma keying and always-on-top.
        Call once after pygame.display.set_mode().
        """
        global _hwnd
        _hwnd = _get_hwnd()

        # Add layered + transparent + tool-window styles
        ex_style = user32.GetWindowLongW(_hwnd, GWL_EXSTYLE)
        ex_style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW
        user32.SetWindowLongW(_hwnd, GWL_EXSTYLE, ex_style)

        # Set chroma-key colour as the transparency colour
        r, g, b = chroma_key
        color_ref = r | (g << 8) | (b << 16)
        user32.SetLayeredWindowAttributes(_hwnd, color_ref, 0, LWA_COLORKEY)

        # Place window topmost
        _set_topmost()

    # ── Global key state (no focus needed) ───────────────────────────────────
    # VK codes
    VK_ESCAPE = 0x1B
    VK_LEFT   = 0x25
    VK_RIGHT  = 0x27
    VK_SPACE  = 0x20
    VK_SHIFT  = 0x10
    VK_F      = 0x46
    VK_Z      = 0x5A

    def get_key_state(vk: int) -> bool:
        """Return True if the key is currently held down (OS-level, no focus needed)."""
        return bool(user32.GetAsyncKeyState(vk) & 0x8000)

    _topmost_counter = 0

    def enforce_topmost():
        """Throttled — SetWindowPos every 30 frames to avoid repaint overhead."""
        global _topmost_counter
        _topmost_counter += 1
        if _topmost_counter >= 30:
            _topmost_counter = 0
            _set_topmost()

    def _set_topmost():
        if _hwnd is None:
            return
        user32.SetWindowPos(
            _hwnd,
            HWND_TOPMOST,
            0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        )


# ── macOS ─────────────────────────────────────────────────────────────────────
elif sys.platform == "darwin":
    def setup(chroma_key: tuple):
        try:
            import AppKit
            import objc

            app = AppKit.NSApplication.sharedApplication()
            # Get the main window (pygame creates one NSWindow)
            windows = app.windows()
            if not windows:
                return
            win = windows[0]
            win.setOpaque_(False)
            win.setBackgroundColor_(AppKit.NSColor.clearColor())
            win.setLevel_(AppKit.NSFloatingWindowLevel + 1)
            win.setIgnoresMouseEvents_(False)
        except Exception as e:
            print(f"[window_manager] macOS setup failed: {e}")

    def enforce_topmost():
        pass   # NSFloatingWindowLevel handles this

# ── Other platforms ───────────────────────────────────────────────────────────
else:
    VK_ESCAPE = 0x1B
    VK_LEFT   = 0x25
    VK_RIGHT  = 0x27
    VK_SPACE  = 0x20
    VK_SHIFT  = 0x10
    VK_F      = 0x46
    VK_Z      = 0x5A

    def setup(chroma_key: tuple):
        print(f"[window_manager] Platform '{sys.platform}' not supported for transparency.")

    def enforce_topmost():
        pass

    def get_key_state(vk: int) -> bool:
        return False
