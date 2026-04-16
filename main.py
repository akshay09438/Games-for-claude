"""
main.py — Entry point.
  • Singleton lock so only one instance can run.
  • Initialises pygame and hands off to Game.
"""
import os
import sys
import tempfile
import atexit
import warnings
warnings.filterwarnings("ignore")   # suppress pygame neon warning

# ── Singleton lock ─────────────────────────────────────────────────────────────
LOCK_FILE = os.path.join(tempfile.gettempdir(), "desktop_mario.lock")

def _is_pid_alive(pid: int) -> bool:
    """Return True only if the process is alive AND still running (not zombie)."""
    if sys.platform == "win32":
        import ctypes
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        exit_code = ctypes.c_ulong(0)
        still_running = kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        kernel32.CloseHandle(handle)
        return bool(still_running) and exit_code.value == STILL_ACTIVE
    else:
        try:
            os.kill(pid, 0)
            return True
        except (ProcessLookupError, PermissionError):
            return False


def _acquire_lock():
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE) as f:
                pid = int(f.read().strip())
            if pid != os.getpid() and _is_pid_alive(pid):
                print("Desktop Mario is already running. Exiting.")
                sys.exit(0)
            # Stale lock — overwrite below
        except (ValueError, IOError):
            pass   # corrupt lock — overwrite

    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))
    atexit.register(_release_lock)

def _release_lock():
    try:
        os.remove(LOCK_FILE)
    except FileNotFoundError:
        pass

_acquire_lock()

# ── Start game ────────────────────────────────────────────────────────────────
import pygame
from game import Game

def main():
    pygame.init()
    pygame.mixer.init()

    try:
        game = Game()
        game.run()
    except Exception as e:
        import traceback
        traceback.print_exc()
    finally:
        _release_lock()   # always clean up lock, even on crash
        pygame.quit()

if __name__ == "__main__":
    main()
