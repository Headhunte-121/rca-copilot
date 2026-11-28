@echo off
setlocal enabledelayedexpansion
title RCA Copilot Teardown
cd /d "%~dp0"

echo =====================================================================
echo           RCA Copilot - Stop Servers
echo =====================================================================
echo.

:: 1. Stop Backend on port 8000
echo Stopping processes on port 8000 (FastAPI)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING') do (
    echo Terminating PID %%a
    taskkill /f /pid %%a >nul 2>&1
)

:: 2. Stop Frontend on port 5173
echo Stopping processes on port 5173 (Vite)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :5173 ^| findstr LISTENING') do (
    echo Terminating PID %%a
    taskkill /f /pid %%a >nul 2>&1
)

echo.
echo [OK] Backend and Frontend servers stopped cleanly.
echo.
set /p STOP_DOCKER="Do you also want to stop the PostgreSQL Docker container? (y/N): "
if /i "%STOP_DOCKER%"=="y" (
    docker compose down
    echo [OK] Docker containers stopped.
)

echo.
echo Done.
pause
