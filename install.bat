@echo off
title EmuHub Installer
echo.
echo  ==============================
echo   EmuHub - Checking dependencies
echo  ==============================
echo.

"D:\Programs\anaconda3\python.exe" -c "import PyQt5, py7zr, requests, PIL; print('All dependencies OK')"
if errorlevel 1 (
    echo Installing py7zr...
    "D:\Programs\anaconda3\Scripts\pip.exe" install py7zr
)

echo.
echo  Launching EmuHub...
"D:\Programs\anaconda3\python.exe" "%~dp0main.py"
pause
