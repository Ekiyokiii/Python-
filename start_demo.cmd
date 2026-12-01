@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Create the Python 3.11 virtual environment and install requirements first. See README.md.
    pause
    exit /b 1
)
echo Open http://127.0.0.1:8000/ in a browser while this window is running.
".venv\Scripts\python.exe" -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
if errorlevel 1 pause
