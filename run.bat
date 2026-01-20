@echo off
TITLE Face Attendance System
echo ==================================================
echo      Face Attendance System - Auto Start
echo ==================================================
echo.

echo [1/3] Checking Python Environment...
if not exist ".venv" (
    echo Virtual environment not found. Creating one...
    python -m venv .venv
)

echo Activating Virtual Environment...
call .venv\Scripts\activate.bat

echo.
echo [2/3] Checking Dependencies & Database...
:: runs setup.py every time to ensure MongoDB and Libs are present
python setup.py

echo.
echo [3/3] Launching System...
echo.

python run.py

pause
