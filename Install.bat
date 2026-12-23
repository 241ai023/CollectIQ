@echo off
setlocal
cd /d "%~dp0"
py -3.12 "scripts\install_local.py" || goto fail
echo CollectIQ installed for the current Windows user. Launch from the Desktop.
pause
exit /b 0
:fail
echo Installation stopped. Check Python 3.12 x64 and the errors above.
pause
exit /b 1
