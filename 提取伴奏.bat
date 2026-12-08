@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -c "import yt_dlp, imageio_ffmpeg, certifi" 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
)
".venv\Scripts\python.exe" web_app.py || goto fail
exit /b 0
:fail
echo Install Python 3.11 or newer, then try again.
pause
exit /b 1
