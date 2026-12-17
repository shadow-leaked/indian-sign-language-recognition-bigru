@echo off
setlocal
cd /d "%~dp0"
".venv_release\Scripts\python.exe" "windows\remove_shortcuts.py"
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
