@echo off
title JSON to CSV Converter

echo ==========================================
echo       JSON to CSV Converter
echo ==========================================
echo.

:: Move to the folder containing this batch file
cd /d "%~dp0"

:: Check Python installation
echo Checking Python installation...

where python >nul 2>&1

if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    echo Please install Python from https://www.python.org/
    pause
    exit /b 1
)

echo Python found.
echo.

:: Create virtual environment if it doesn't exist
if not exist ".venv\Scripts\python.exe" (

    echo Creating Python virtual environment...

    python -m venv .venv

    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )

    echo Virtual environment created.
    echo.
)

:: Activate virtual environment
echo Activating virtual environment...

call .venv\Scripts\activate.bat

if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment.
    pause
    exit /b 1
)

:: Check required Python packages
echo Checking required Python packages...

python -c "import flask, waitress" >nul 2>&1

if errorlevel 1 (
    echo Installing required packages...
    python -m pip install flask waitress

    if errorlevel 1 (
        echo ERROR: Failed to install required packages.
        pause
        exit /b 1
    )
) else (
    echo All required packages are installed.
)

echo.
echo ==========================================
echo Starting Uma Data Extractor...
echo ==========================================
echo.

:: Open browser after a short delay
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:5000"

:: Start Flask application
python app.py

echo.
echo Application has stopped.

:: Deactivate virtual environment
call deactivate

pause