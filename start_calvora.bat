@echo off
title Calvora Calendar Booking Server
cd /d "%~dp0"

echo ==================================================
echo   Calvora - Calendar Booking SaaS
echo ==================================================
echo   Login / Dashboard : http://127.0.0.1:8000/bookings/login
echo   Public Booking    : http://127.0.0.1:8000/book/northstar-studio
echo.
echo   Demo Admin : admin@calvora.local / CalvoraDemo123!
echo   Demo Staff : alex@calvora.local  / StaffDemo123!
echo ==================================================
echo.

netstat -ano | findstr ":8000 " | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (
    echo Server is already running on port 8000. Opening browser...
    start http://127.0.0.1:8000/bookings/login
    timeout /t 2 >nul
    exit /b 0
)

set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"

echo Starting server...
start /min cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8000/bookings/login"
"%PY%" -m uvicorn app:app --host 127.0.0.1 --port 8000
echo.
pause
