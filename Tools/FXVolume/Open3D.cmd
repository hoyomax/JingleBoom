@echo off
setlocal
set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -X utf8 -B "%~dp0inspect3d.py"
if errorlevel 1 pause
endlocal
