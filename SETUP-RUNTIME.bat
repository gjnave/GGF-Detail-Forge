@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
type "disclaimer.md"
if not defined GGF_UNATTENDED pause
type "about.nfo"
set "UV_PYTHON_INSTALL_DIR=%CD%\runtime\python"
set "UV_PYTHON_BIN_DIR=%CD%\runtime\bin"
set "UV_CACHE_DIR=%CD%\runtime\cache"
set "UV_LINK_MODE=copy"
if not exist "runtime" mkdir "runtime"
if not exist "runtime\temp" mkdir "runtime\temp"
set "TEMP=%CD%\runtime\temp"
set "TMP=%TEMP%"
if exist "runtime\uv.exe" goto uv_ready
curl.exe --fail --location --retry 3 --output "runtime\uv.zip" "https://github.com/astral-sh/uv/releases/download/0.9.11/uv-x86_64-pc-windows-msvc.zip"
if errorlevel 1 goto failed
certutil -hashfile "runtime\uv.zip" SHA256 | findstr /i /c:"45a3ff2a68c246ed9fd2d9df032496c1beebe480357f356ac25d2cb144884c30" >nul
if errorlevel 1 goto failed
tar -xf "runtime\uv.zip" -C "runtime"
if errorlevel 1 goto failed
:uv_ready
if exist "Detail-Forge\.venv\Scripts\python.exe" goto environment_ready
"runtime\uv.exe" venv --managed-python --python 3.12.12 "Detail-Forge\.venv"
if errorlevel 1 goto failed
:environment_ready
"Detail-Forge\.venv\Scripts\python.exe" "Detail-Forge\setup_app.py"
if errorlevel 1 goto failed
echo.
echo Setup complete. Open RUN.bat to start Detail Forge.
if not defined GGF_UNATTENDED pause
exit /b 0
:failed
echo.
echo Setup is INCOMPLETE. Review the error above. Files and partial downloads are preserved.
echo Check available disk space and internet access, then run INSTALL.bat again.
if not defined GGF_UNATTENDED pause
exit /b 1
