@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "GGF_FORGE_UPDATE_DIR=%CD%"
if not exist runtime mkdir runtime
set "NEXT=runtime\update-%RANDOM%-%RANDOM%.bat"
curl.exe -fL --retry 2 -o "%NEXT%" https://raw.githubusercontent.com/gjnave/GGF-Detail-Forge/main/INSTALL.bat || goto mirror
goto check
:mirror
curl.exe -fL --retry 2 -o "%NEXT%" https://codeberg.org/Cognibuild/GGF-Detail-Forge/raw/branch/main/INSTALL.bat || goto failed
:check
findstr /c:"GGF_FORGE_UPDATE_DIR" "%NEXT%" >nul || goto failed
call "%NEXT%" || goto failed
copy /y "%NEXT%" INSTALL.bat >nul || goto failed
exit /b 0
:failed
echo Update incomplete. Review the message and retry UPDATE.bat.
if not defined GGF_UNATTENDED pause
exit /b 1
