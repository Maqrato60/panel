@echo off
REM Uruchamia KryptoPortfel lokalnie: http://localhost:8080
cd /d "%~dp0"
start "" http://localhost:8080
where node >nul 2>nul
if %errorlevel%==0 (
  node serve.js 8080
) else (
  echo Brak Node.js - uzywam Pythona.
  python -m http.server 8080 --bind 127.0.0.1
)
pause
