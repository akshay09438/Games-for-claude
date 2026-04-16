@echo off
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo ERROR: Game failed to start. Make sure pygame-ce is installed:
    echo   pip install pygame-ce
    pause
)
