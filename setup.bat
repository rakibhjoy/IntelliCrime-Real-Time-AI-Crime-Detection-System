@echo off
REM ============================================
REM IntelliCrime - Windows Quick Setup
REM ============================================

echo.
echo  IntelliCrime Setup
echo ========================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

REM Create virtual environment
if not exist "venv" (
    echo  Creating virtual environment...
    python -m venv venv
)

REM Activate venv
call venv\Scripts\activate.bat

REM Install dependencies
echo  Installing dependencies...
pip install -r requirements.txt

REM Run migrations
echo  Setting up database...
python manage.py makemigrations dashboard
python manage.py migrate

REM Setup default data
echo  Creating default users...
python manage.py setup_intellicrime --demo

echo.
echo ============================================
echo  Setup Complete!
echo ============================================
echo.
echo To start the server:
echo   python manage.py runserver
echo.
echo Dashboard: http://127.0.0.1:8000/
echo Admin:     admin / admin1234
echo Officer:   officer / officer1234
echo.
pause
echo Officer:   officer / officer1234
echo.
pause
