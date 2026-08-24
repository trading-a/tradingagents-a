@echo off
title TradingAgents-MCP - Starting...

echo ========================================
echo   TradingAgents-MCP - Starting...
echo ========================================
echo.

cd /d "%~dp0"


echo [1/1] Starting backend (http://127.0.0.1:8100)...
echo.
call .venv\Scripts\activate.bat
python -m app.mcp_server

pause
