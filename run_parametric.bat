@echo off
chcp 65001 >nul
title Parametric - Browser 3D CAD
cd /d "%~dp0"

echo ============================================
echo   Parametric  Browser-based 3D CAD/CAM
echo   Local: http://127.0.0.1:5581/
echo ============================================
echo.

where npm >nul 2>nul
if errorlevel 1 (
    echo [ERROR] npm not found. Install Node.js 22.12+ first.
    echo.
    pause >nul
    exit /b 1
)

if not exist "node_modules" (
    echo First run: installing dependencies, includes ~46MB OpenCascade WASM kernel...
    call npm install --no-audit --no-fund
    if errorlevel 1 (
        echo [ERROR] npm install failed. Check your network and retry.
        echo.
        pause >nul
        exit /b 1
    )
)

echo Starting dev server, opening browser shortly...
echo Close this window or press Ctrl+C to stop the server.
echo.
start http://127.0.0.1:5581/
call npm run dev

echo.
echo ============================================
echo   Server stopped. Press any key to close.
echo ============================================
pause >nul
