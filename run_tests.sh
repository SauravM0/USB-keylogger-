#!/bin/bash
# Shell script to run tests on macOS/Linux

echo "========================================"
echo "Running Keystroke Analyzer Test Suite"
echo "========================================"
echo

# Check if pytest is installed
if ! python -m pytest --version &> /dev/null; then
    echo "ERROR: pytest is not installed"
    echo "Installing pytest..."
    pip install pytest pytest-cov
fi

echo "Running all tests..."
python -m pytest tests/ -v --tb=short

echo
echo "========================================"
echo "Running tests with coverage..."
echo "========================================"
python -m pytest tests/ --cov=. --cov-report=term-missing --cov-report=html

echo
echo "Coverage report generated in htmlcov/index.html"
echo
