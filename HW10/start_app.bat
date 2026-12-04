@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found. Please install Python 3.10 or newer.
  pause
  exit /b 1
)
python interactive_app.py
if errorlevel 1 pause

