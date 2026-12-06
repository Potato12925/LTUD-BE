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

title LearnGraph AI - First Time Setup
color 0B

echo ==================================================
echo          LEARNGRAPH AI - BACKEND SETUP
echo ==================================================
echo.

REM ==================================================
REM 1. Check required project files
REM ==================================================

echo [1/8] Checking project files...

if not exist "requirements.txt" (
    echo [ERROR] requirements.txt not found.
    goto :error
)

if not exist "compose.yaml" (
    echo [ERROR] compose.yaml not found.
    goto :error
)

if not exist "run.py" (
    echo [ERROR] run.py not found.
    goto :error
)

if not exist "exec.bat" (
    echo [ERROR] exec.bat not found.
    goto :error
)

echo [SUCCESS] Project files are valid.
echo.

REM ==================================================
REM 2. Check Python
REM ==================================================

echo [2/8] Checking Python...

python --version >nul 2>&1

if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python and try again.
    goto :error
)

python --version

echo [SUCCESS] Python is available.
echo.

REM ==================================================
REM 3. Check Docker
REM ==================================================

echo [3/8] Checking Docker...

docker --version >nul 2>&1

if errorlevel 1 (
    echo [ERROR] Docker is not installed.
    echo Please install Docker Desktop.
    goto :error
)

docker compose version >nul 2>&1

if errorlevel 1 (
    echo [ERROR] Docker Compose is not available.
    goto :error
)

docker info >nul 2>&1

if errorlevel 1 (
    echo [ERROR] Docker Engine is not running.
    echo Please start Docker Desktop and try again.
    goto :error
)

docker --version
docker compose version

echo [SUCCESS] Docker is ready.
echo.

REM ==================================================
REM 4. Create environment configuration
REM ==================================================

echo [4/8] Setting up environment configuration...

if not exist ".env" (
    if not exist ".env.example" (
        echo [ERROR] .env.example not found.
        goto :error
    )

    copy /Y ".env.example" ".env" >nul

    if errorlevel 1 (
        echo [ERROR] Failed to create .env file.
        goto :error
    )

    echo [SUCCESS] .env created from .env.example.
) else (
    echo [INFO] .env already exists. Skipping...
)

echo.

REM ==================================================
REM 5. Create Python virtual environment
REM ==================================================

echo [5/8] Setting up Python virtual environment...

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating virtual environment...

    python -m venv .venv

    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        goto :error
    )

    echo [SUCCESS] Virtual environment created.
) else (
    echo [INFO] Virtual environment already exists.
)

set "VENV_PYTHON=%~dp0.venv\Scripts\python.exe"

"%VENV_PYTHON%" --version

if errorlevel 1 (
    echo [ERROR] Virtual environment is invalid.
    goto :error
)

echo.

REM ==================================================
REM 6. Install Python dependencies
REM ==================================================

echo [6/8] Installing Python dependencies...

echo [INFO] Upgrading pip...

"%VENV_PYTHON%" -m pip install --upgrade pip

if errorlevel 1 (
    echo [ERROR] Failed to upgrade pip.
    goto :error
)

echo.
echo [INFO] Installing requirements.txt...

"%VENV_PYTHON%" -m pip install -r requirements.txt

if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    goto :error
)

echo.
echo [INFO] Checking installed dependencies...

"%VENV_PYTHON%" -m pip check

if errorlevel 1 (
    echo [ERROR] Dependency conflicts detected.
    goto :error
)

echo [SUCCESS] Dependencies installed successfully.
echo.

REM ==================================================
REM 7. Prepare Docker images
REM ==================================================

echo [7/8] Preparing Docker images...

echo [INFO] Validating Docker Compose configuration...

docker compose config --quiet

if errorlevel 1 (
    echo [ERROR] Invalid Docker Compose configuration.
    goto :error
)

echo.
echo [INFO] Pulling Docker images...

docker compose pull

if errorlevel 1 (
    echo [ERROR] Failed to pull Docker images.
    goto :error
)

echo.
echo [INFO] Building Docker images...

docker compose build

if errorlevel 1 (
    echo [ERROR] Failed to build Docker images.
    goto :error
)

echo [SUCCESS] Docker images are ready.
echo.

REM ==================================================
REM 8. Execute backend
REM ==================================================

echo [8/8] Starting LearnGraph AI Backend...
echo.

echo ==================================================
echo             SETUP COMPLETED SUCCESSFULLY
echo ==================================================
echo.
echo [INFO] Launching exec.bat...
echo.

call "%~dp0exec.bat"

if errorlevel 1 (
    echo [ERROR] Failed to start backend.
    goto :error
)

endlocal
exit /b 0

REM ==================================================
REM Error handler
REM ==================================================

:error
echo.
echo ==================================================
echo                    SETUP FAILED
echo ==================================================
echo.
echo Please resolve the error above and run start.bat again.
echo.

color 0C
pause

endlocal
exit /b 1