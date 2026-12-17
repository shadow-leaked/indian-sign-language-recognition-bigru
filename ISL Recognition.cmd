@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv_release\Scripts\python.exe" (
    echo Release environment missing. Run Install.cmd first.
    pause
    exit /b 1
)
".venv_release\Scripts\python.exe" "windows\launch.py" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" pause
exit /b %RC%
