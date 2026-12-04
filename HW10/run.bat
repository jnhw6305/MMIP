@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found. Please install Python 3.10 or newer.
  exit /b 1
)
python verify.py
if errorlevel 1 exit /b 1
python run_all.py
echo.
echo Run completed. See results\all_assignments_summary.json for details.

