@echo off
setlocal
cd /d "%~dp0"
if exist ".venv_release\Scripts\python.exe" (
    ".venv_release\Scripts\python.exe" "windows\setup.py"
    goto done
)
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "windows\setup.py"
    goto done
)
where py.exe >nul 2>&1
if not errorlevel 1 (
    py -3.12 "windows\setup.py"
    goto done
)
python "windows\setup.py"
:done
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
