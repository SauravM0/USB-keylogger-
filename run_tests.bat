@echo off
REM Batch script to run tests on Windows

echo ========================================
echo Running Keystroke Analyzer Test Suite
echo ========================================
echo.

REM Check if pytest is installed
python -m pytest --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pytest is not installed
    echo Installing pytest...
    pip install pytest pytest-cov
)

echo Running all tests...
python -m pytest tests/ -v --tb=short

echo.
echo ========================================
echo Running tests with coverage...
echo ========================================
python -m pytest tests/ --cov=. --cov-report=term-missing --cov-report=html

echo.
echo Coverage report generated in htmlcov/index.html
echo.
pause
