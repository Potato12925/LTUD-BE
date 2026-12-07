@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto :fail
echo [INFO] Generating pgAdmin configuration...

".venv\Scripts\python.exe" scripts\setup_pgadmin.py

if errorlevel 1 (
    echo [ERROR] Failed to generate pgAdmin configuration.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" goto :setup_required
if not exist ".env" goto :setup_required
if not exist "compose.yaml" goto :setup_required
if not exist "docker\init\001_schema.sql" goto :setup_required
if not exist "run.py" goto :setup_required

docker compose version >nul 2>&1 || goto :docker_error
docker info >nul 2>&1 || goto :docker_error

echo Starting PostgreSQL, pgAdmin, and Redis...
docker compose config --quiet || goto :fail
docker compose up -d --no-build --pull never --wait --wait-timeout 120 || goto :fail
docker compose ps || goto :fail

echo Checking PostgreSQL schema...
docker compose exec -T postgres sh -c "psql -v ON_ERROR_STOP=1 -U $POSTGRES_USER -d $POSTGRES_DB -c 'SELECT 1 FROM public.users LIMIT 0;'" || goto :fail

echo Starting Flask in a separate terminal...
start "LearnGraph Flask Backend" "%ComSpec%" /k .venv\Scripts\python.exe run.py
if errorlevel 1 goto :fail

echo Flask terminal opened. Check its output for startup errors.
echo Default Swagger: http://localhost:5000/apidocs/
echo Default pgAdmin: http://localhost:5050/
echo Docker services remain running after this window closes.
pause
exit /b 0

:setup_required
echo ERROR: Run start.bat first and verify project files exist.
goto :fail
:docker_error
echo ERROR: Start Docker Desktop and ensure Docker Compose is installed.
:fail
echo Startup failed. Review the error above.
pause
exit /b 1
