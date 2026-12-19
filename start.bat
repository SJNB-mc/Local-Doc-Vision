@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto run
for %%V in (3.12 3.11 3.13 3.10 3.14 3) do (
  py -%%V -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
  if not errorlevel 1 (
    py -%%V -m venv .venv
    if errorlevel 1 goto fail
    goto run
  )
)
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
  echo Please install 64-bit Python 3.12 from python.org.
  goto fail
)
python -m venv .venv
if errorlevel 1 goto fail
:run
".venv\Scripts\python.exe" -X utf8 launch.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. Please keep this window for troubleshooting.
pause
exit /b 1
