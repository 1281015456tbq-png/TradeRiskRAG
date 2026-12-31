@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "P="
if exist ".venv\Scripts\python.exe" set "P=%cd%\.venv\Scripts\python.exe"
if not defined P for /D %%D in ("%ProgramFiles%\WorkBuddy\versions\*") do if exist "%%~fD\resources\vendor\python\python.exe" set "P=%%~fD\resources\vendor\python\python.exe"
if not defined P set "P=python"
"%P%" -c "import sys; assert sys.version_info >= (3,10)"
if errorlevel 1 goto err
if exist data\index.npz goto ready
"%P%" -c "import numpy,pymupdf" || goto err
"%P%" download.py || goto err
"%P%" extract.py || goto err
"%P%" sections.py || goto err
"%P%" indexer.py || goto err
:ready
"%P%" -c "import numpy" || goto err
if "%1"=="check" exit /b 0
"%P%" -c "import urllib.request as u,json;assert json.load(u.urlopen('http://127.0.0.1:8766/meta',timeout=2))['count']==16385" >nul 2>nul
if not errorlevel 1 (
 start "" "http://127.0.0.1:8766/"
 exit /b 0
)
"%P%" app.py
if not errorlevel 1 exit /b 0
:err
echo Please check README.md for Python setup and troubleshooting.
pause
exit /b 1
