@echo off
setlocal
cd /d "%~dp0"

rem Try workspace virtual environment first, then system PATH
if exist "..\..\.venv\Scripts\pythonw.exe" (
    start "" "..\..\.venv\Scripts\pythonw.exe" -m castspin gui
    exit /b 0
)

where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw -m castspin gui
    exit /b 0
)

where python >nul 2>nul
if %errorlevel%==0 (
    python -m castspin gui
    exit /b %errorlevel%
)

echo Error: Python 3 not found. Please install Python 3.9+ with numpy and pillow.
pause
exit /b 1
