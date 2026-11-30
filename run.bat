@echo off
setlocal
title RCA Copilot Launcher
cd /d "%~dp0"

echo =====================================================================
echo           RCA Copilot - Startup
echo =====================================================================
echo.

:: 1. Check Docker and Start PostgreSQL
echo [1/4] Checking PostgreSQL Docker container...
docker info >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Docker does not appear to be running.
    echo Please make sure Docker Desktop is started if using Docker Postgres.
    echo.
) else (
    echo Starting PostgreSQL via Docker Compose and waiting until it is ready...
    docker compose up -d --wait postgres
    if errorlevel 1 (
        echo [WARNING] PostgreSQL did not report ready. Check: docker compose logs postgres
    ) else (
        echo [OK] PostgreSQL is ready.
    )
)
echo.

:: 2. Check Python Virtual Environment & Initialize Database
echo [2/4] Verifying Backend environment and database...
if not exist "%~dp0backend\venv\Scripts\python.exe" (
    echo [ERROR] Python venv not found at backend\venv
    echo Please create the virtual environment first:
    echo   cd backend
    echo   python -m venv venv
    echo   venv\Scripts\python -m pip install -e ".[dev]"
    pause
    exit /b 1
)

echo Initializing database schema, migrations, and demo users...
"%~dp0backend\venv\Scripts\python.exe" "%~dp0backend\scripts\init_db.py"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Database setup failed, so the servers were not started.
    echo Make sure Docker Desktop is running, then run this file again.
    pause
    exit /b 1
)
echo [OK] Database schema and users initialized.
echo.

:: 3. Launch Backend (FastAPI on port 8000, or 8001 if another program already uses 8000)
set "BACKEND_PORT=8000"
netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul
if not errorlevel 1 set "BACKEND_PORT=8001"
if "%BACKEND_PORT%"=="8001" (
    netstat -ano | findstr /R /C:":8001 .*LISTENING" >nul
    if not errorlevel 1 (
        echo [ERROR] Ports 8000 and 8001 are both in use by other programs.
        echo Close one of them, then run this file again.
        pause
        exit /b 1
    )
    echo [NOTICE] Port 8000 is already used by another program, so the backend will use port 8001.
)
echo [3/4] Launching FastAPI Backend on http://localhost:%BACKEND_PORT% ...
start "RCA Copilot Backend (FastAPI - Port %BACKEND_PORT%)" /d "%~dp0backend" cmd /k "venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port %BACKEND_PORT%"

:: 4. Launch Frontend (Vite on Port 5173)
echo [4/4] Launching Frontend on http://localhost:5173 ...
if not exist "%~dp0frontend\node_modules" (
    echo [NOTICE] Installing frontend node dependencies first...
    pushd "%~dp0frontend"
    call npm install
    popd
)
start "RCA Copilot Frontend (Vite - Port 5173)" /d "%~dp0frontend" cmd /k "set BACKEND_URL=http://localhost:%BACKEND_PORT%&& npm run dev"

echo.
echo =====================================================================
echo               RCA Copilot Launched
echo =====================================================================
echo.
echo   Frontend UI : http://localhost:5173
echo   Backend API : http://localhost:%BACKEND_PORT%/docs
echo.
echo   Demo Login Credentials ^& Role Permissions:
echo   -------------------------------------------------------------------
echo   Role            Email                   Password        Permissions
echo   -------------------------------------------------------------------
echo   QP Approver     qp@demo.local           ChangeMe-QP-1   Full access (defer gaps ^& sign)
echo   Investigator    investigator@demo.local  ChangeMe-INV-1  All except deferring ^& signing
echo   -------------------------------------------------------------------
echo.
echo Opening browser in 3 seconds...
timeout /t 3 /nobreak >nul
start "" http://localhost:5173

echo.
echo To shut down the servers at any time, run: stop.bat
echo =====================================================================
echo.
pause
