@echo off
title TradingAgents-A - Starting...

echo ========================================
echo   TradingAgents-A - Starting...
echo ========================================
echo.

cd /d "%~dp0"


echo [1/1] Starting backend (http://127.0.0.1:8000)...
echo.
call .venv\Scripts\activate.bat
python -m app

pause
