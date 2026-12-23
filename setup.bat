@echo off
title FinePrint
cd /d "%~dp0backend"

where py >nul 2>nul
if %errorlevel%==0 (set "PY=py -3") else (set "PY=python")

if not exist ".venv\Scripts\python.exe" (
  echo Setting up FinePrint - first run only, takes about a minute...
  %PY% -m venv .venv
  if errorlevel 1 goto nopy
)
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements-run.txt
if errorlevel 1 goto pipfail

echo.
echo ================================================================
echo   FinePrint is running.  Keep this window open.
echo.
echo   On this laptop:   http://localhost:8000
echo   On a phone or another laptop (same Wi-Fi / hotspot), open in a browser:
powershell -NoProfile -Command "Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | ForEach-Object { '      http://' + $_.IPAddress + ':8000      (' + $_.InterfaceAlias + ')' }"
echo.
echo   The Android app's Settings ^> Server address takes the same address.
echo   If Windows asks to allow Python through the firewall, click Allow.
echo   Stop the server: close this window or press Ctrl+C.
echo ================================================================
echo.
set "ENVF="
if exist ".env" set "ENVF=--env-file .env"
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep 4; Start-Process 'http://localhost:8000/'"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 %ENVF%
pause
exit /b

:nopy
echo Python was not found. Install Python 3.11+ from python.org and tick "Add to PATH".
pause
exit /b

:pipfail
echo Installing packages failed. Check your internet connection and run this again.
pause
exit /b
