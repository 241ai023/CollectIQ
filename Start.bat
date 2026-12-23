@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto fail
)
if not exist ".venv\ready10rc1" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
  ".venv\Scripts\python.exe" -m pip install -e . --no-deps --no-build-isolation || goto fail
  echo installed > ".venv\ready10rc1"
)
".venv\Scripts\python.exe" -m collectiq || goto fail
exit /b 0
:fail
echo Check Python 3.12 and the connection, then read README.md.
pause
exit /b 1
