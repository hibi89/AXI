@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 -I -B -X utf8 mvp.py --open
goto finish
:usepython
python -I -B -X utf8 mvp.py --open
:finish
if errorlevel 1 (
  echo Check Python 3.11+ and extract the entire ZIP into a writable folder.
  pause
  exit /b 1
)
exit /b 0
