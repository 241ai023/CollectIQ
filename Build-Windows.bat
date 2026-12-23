@echo off
setlocal
cd /d "%~dp0"
echo CollectIQ 1.0 RC1 - Windows x64 release builder
echo Close running CollectIQ windows before continuing.
if not exist ".buildenv\Scripts\python.exe" py -3.12 -m venv .buildenv
set "PY=%~dp0.buildenv\Scripts\python.exe"
"%PY%" -c "import struct,sys; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8" || goto fail
"%PY%" -m pip install -r requirements.txt -r trial-requirements.txt pyinstaller==6.22.3 || goto fail
"%PY%" -m pip install -e . --no-deps --no-build-isolation || goto fail
"%PY%" "scripts\build_app.py" || goto fail
echo Standalone app ready in dist\CollectIQ. Keep the entire folder together.
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC for %%I in (ISCC.exe) do set "ISCC=%%~$PATH:I"
if not defined ISCC goto portable
"%ISCC%" "deployment\windows\CollectIQ.iss" || goto fail
echo Installer ready in release\CollectIQ_Setup.exe
goto done
:portable
echo Inno Setup 6 was not found. The standalone application is ready.
echo To create the installer later, compile deployment\windows\CollectIQ.iss with Inno Setup 6.
:done
pause
exit /b 0
:fail
echo Build stopped. Check the messages above and CollectIQ-check.log if available.
pause
exit /b 1
