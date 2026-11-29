@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "HASH=6310ca70616a5afcc870893b07a464d2a6f641d7a58e5c02deb24a98176af335"
set "ARCHIVE=runtime\source-%HASH%.zip"
if not exist runtime mkdir runtime
if exist "%ARCHIVE%" (
 call :verify
 if not errorlevel 1 goto extract
)
set "URL=https://raw.githubusercontent.com/gjnave/GGF-Detail-Forge/main/release/Detail-Forge-source-v1.zip"
if defined GGF_SOURCE_URL set "URL=%GGF_SOURCE_URL%"
call :fetch "%URL%"
if not errorlevel 1 goto extract
call :fetch "https://codeberg.org/Cognibuild/GGF-Detail-Forge/raw/branch/main/release/Detail-Forge-source-v1.zip"
if errorlevel 1 goto failed
:extract
tar.exe -xf "%ARCHIVE%"
if errorlevel 1 goto failed
call SETUP-RUNTIME.bat
exit /b %errorlevel%
:fetch
curl.exe --fail --location --retry 2 --output "%ARCHIVE%" "%~1"
if errorlevel 1 exit /b 1
:verify
certutil -hashfile "%ARCHIVE%" SHA256 | findstr /i /c:"%HASH%" >nul
exit /b %errorlevel%
:failed
echo Could not fetch, verify, or extract the Detail Forge source. Check connectivity and rerun INSTALL.bat.
if not defined GGF_UNATTENDED pause
exit /b 1
