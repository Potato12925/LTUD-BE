@echo off
setlocal EnableExtensions
cd /d "%~dp0"
echo [INFO] Generating pgAdmin configuration...

".venv\Scripts\python.exe" scripts\setup_pgadmin.py

if errorlevel 1 (
    echo [ERROR] Failed to generate pgAdmin configuration.
    pause
    exit /b 1
)
title Reset PostgreSQL Database

if not exist "compose.yaml" goto :missing
if not exist ".env" goto :missing
if not exist "docker\init\001_schema.sql" goto :missing

docker info >nul 2>&1
if errorlevel 1 goto :failed
docker compose config -q
if errorlevel 1 goto :failed

echo WARNING: All PostgreSQL data will be permanently deleted.
echo pgAdmin data will be preserved.
choice /C YN /N /M "Reset database? [Y/N]: "
if errorlevel 2 goto :cancelled

rem Ensure the service container exists so its actual volume can be inspected.
docker compose create postgres
if errorlevel 1 goto :failed
set "DB_CONTAINER="
for /f "delims=" %%I in ('docker compose ps -a -q postgres') do set "DB_CONTAINER=%%I"
if not defined DB_CONTAINER goto :failed

set "DB_VOLUME="
for /f "delims=" %%I in ('docker inspect --format "{{range .Mounts}}{{if eq .Destination `/var/lib/postgresql/data`}}{{.Name}}{{end}}{{end}}" %DB_CONTAINER%') do set "DB_VOLUME=%%I"
if not defined DB_VOLUME goto :failed

set "VOLUME_KEY="
for /f "delims=" %%I in ('docker volume inspect --format "{{index .Labels `com.docker.compose.volume`}}" "%DB_VOLUME%"') do set "VOLUME_KEY=%%I"
if not "%VOLUME_KEY%"=="postgres_data" goto :failed

echo [1/4] Stopping services...
docker compose stop pgadmin postgres
if errorlevel 1 goto :failed

echo [2/4] Removing PostgreSQL container and volume...
docker compose rm -f postgres
if errorlevel 1 goto :failed
docker volume rm "%DB_VOLUME%"
if errorlevel 1 goto :failed

echo [3/4] Recreating PostgreSQL and running init SQL...
docker compose up -d --wait postgres
if errorlevel 1 goto :failed

echo [4/4] Starting pgAdmin...
docker compose up -d pgadmin
if errorlevel 1 goto :failed

docker compose ps
echo Database reset completed. Check PostgreSQL logs for initialization details.
pause
exit /b 0

:missing
echo ERROR: compose.yaml, .env or docker\init\001_schema.sql is missing.
goto :failed

:cancelled
echo Reset cancelled.
pause
exit /b 0

:failed
echo ERROR: Reset could not be completed. Review the output above.
pause
exit /b 1
