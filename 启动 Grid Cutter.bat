@echo off
chcp 65001 >nul
set "PROJECT_DIR=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_DIR%Start-GridCutter.ps1" -NoPauseOnError
if errorlevel 1 (
    echo.
    echo Grid Cutter failed to start. See the message above.
    pause
)
