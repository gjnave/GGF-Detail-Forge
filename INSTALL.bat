@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if defined GGF_FORGE_UPDATE_DIR cd /d "%GGF_FORGE_UPDATE_DIR%"
if not exist runtime mkdir runtime
call :source "https://codeberg.org/Cognibuild/GGF-Detail-Forge/archive/f2bf9e4e5340ac0a5090e2004548a8fc464c8845.zip" "d4bae1d202008418bc6d6c06b6809d77cf1436c3026954938905d79b81224a11" "ggf-detail-forge"
if not errorlevel 1 goto install
call :source "https://github.com/gjnave/GGF-Detail-Forge/archive/0b1eba02375e416c58dd4cd8f092d6c67f5610d0.zip" "b812e420e8715d4de8c29e4ad8aafb21c84884e152ccc4bfc3766be9752542a4" "GGF-Detail-Forge-0b1eba02375e416c58dd4cd8f092d6c67f5610d0"
if not errorlevel 1 goto install
goto failed
:source
set "ARCHIVE=runtime\source-%~2.zip"
set "PREFIX=%~3"
set "URL=%~1"
if defined GGF_SOURCE_URL set "URL=%GGF_SOURCE_URL%"
if exist "%ARCHIVE%" (
  certutil -hashfile "%ARCHIVE%" SHA256 | findstr /i /x /c:"%~2" >nul && exit /b 0
)
curl.exe -fL --retry 2 --connect-timeout 15 -o "%ARCHIVE%" "%URL%" || exit /b 1
certutil -hashfile "%ARCHIVE%" SHA256 | findstr /i /x /c:"%~2" >nul
exit /b %errorlevel%
:install
set "STAGE=runtime\setup-%RANDOM%-%RANDOM%"
mkdir "%STAGE%" || goto failed
tar.exe -xf "%ARCHIVE%" -C "%STAGE%" --strip-components 1 "%PREFIX%/Detail-Forge" "%PREFIX%/SETUP-RUNTIME.bat" "%PREFIX%/RUN.bat" "%PREFIX%/disclaimer.md" || goto failed
if not exist "%STAGE%\Detail-Forge\interface.py" goto failed
if exist "Detail-Forge\interface.py" copy /y "Detail-Forge\interface.py" "%STAGE%\previous-interface.py" >nul
xcopy "%STAGE%\Detail-Forge" "Detail-Forge\" /e /i /y /q >nul || goto failed
for %%F in (SETUP-RUNTIME.bat RUN.bat disclaimer.md) do copy /y "%STAGE%\%%F" "%%F" >nul || goto failed
call SETUP-RUNTIME.bat
exit /b %errorlevel%
:failed
echo Setup incomplete. Review the error and run INSTALL.bat again.
if not defined GGF_UNATTENDED pause
exit /b 1
