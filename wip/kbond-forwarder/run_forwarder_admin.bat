@echo off
rem Double-click to run kbond_forwarder.py as Administrator.
rem K-Bond Messenger runs elevated, so a non-admin process cannot type into its windows.
rem Extra arguments are passed through, e.g.  run_forwarder_admin.bat --to 1n
net session >nul 2>&1
if %errorlevel% equ 0 goto :run
if "%~1"=="" (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
) else (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%*' -Verb RunAs"
)
exit /b
:run
cd /d "%~dp0"
python kbond_forwarder.py %*
if %errorlevel% neq 0 pause
