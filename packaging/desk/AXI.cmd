@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if exist "%~dp0AXI.exe" (
  start "" "%~dp0AXI.exe"
  exit /b
)
where py.exe >nul 2>&1
if not errorlevel 1 (
  py -3 -I -B -X utf8 "%~dp0AXI.pyz"
) else (
  python -I -B -X utf8 "%~dp0AXI.pyz"
)
if errorlevel 1 (
  echo Please use AXI.exe or install Python 3.11+ with Tk.
  pause
  exit /b 1
)
