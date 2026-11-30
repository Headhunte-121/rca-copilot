@echo off
setlocal enabledelayedexpansion
title RCA Copilot Teardown
cd /d "%~dp0"

echo =====================================================================
echo           RCA Copilot - Stop Servers
echo =====================================================================
echo.

:: Only this app's processes are stopped: Python on the backend ports and Node on the frontend port.
:: Other programs on the same ports, such as Docker publishing another project on 8000, are left alone.
echo Stopping the backend (FastAPI on port 8000 or 8001)...
call :stop_port 8000 python.exe
call :stop_port 8001 python.exe
echo Stopping the frontend (Vite on port 5173)...
call :stop_port 5173 node.exe

echo.
echo [OK] Backend and Frontend servers stopped.
echo.
set /p STOP_DOCKER="Do you also want to stop the PostgreSQL Docker container? (y/N): "
if /i "%STOP_DOCKER%"=="y" (
    docker compose down
    echo [OK] Docker containers stopped.
)

echo.
echo Done.
pause
exit /b 0

:stop_port
for /f "tokens=5" %%a in ('netstat -aon ^| findstr /R /C:":%1 .*LISTENING"') do (
    tasklist /fi "pid eq %%a" /fi "imagename eq %2" | find /i "%2" >nul && (
        echo   Stopping %2 PID %%a on port %1
        taskkill /f /pid %%a >nul 2>&1
    )
)
exit /b 0
