@echo off
setlocal
cd /d "%~dp0"
type "Detail-Forge\assets\about.nfo"
set PYTHONUTF8=1
if not exist "Detail-Forge\.venv\Scripts\python.exe" (
 echo Run INSTALL.bat first.
 if not defined GGF_UNATTENDED pause
 exit /b 1
)
"Detail-Forge\.venv\Scripts\python.exe" "Detail-Forge\interface.py"
if errorlevel 1 (
 if not defined GGF_UNATTENDED pause
 exit /b 1
)
exit /b 0
