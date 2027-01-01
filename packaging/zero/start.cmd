@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0AX-ZERO.html" goto incomplete
start "" "%~dp0AX-ZERO.html"
exit /b 0
:incomplete
echo Extract the entire AX-ZERO archive to a new directory first.
pause
exit /b 2
