@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
py -3.11 -m venv .venv || python -m venv .venv || goto fail
:install
".venv\Scripts\python.exe" -c "import pandas" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" run.py || goto fail
start "" "results.html"
exit /b 0
:fail
pause
exit /b 1
