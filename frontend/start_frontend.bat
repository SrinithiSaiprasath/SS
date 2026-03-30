@echo off
REM SeaSense Frontend Launcher
REM This script runs the Streamlit frontend application

echo Starting SeaSense Frontend...
echo.

REM Run streamlit using python module
python -m streamlit run SeaSense_app.py

pause
