@echo off
setlocal

:: Always work in the folder where this .bat file lives,
:: regardless of how it was launched.
cd /d "%~dp0"

echo Installing build dependencies...
pip install --quiet pyinstaller pillow

echo.
echo Building resize1200.exe ...
pyinstaller ^
    --onefile ^
    --console ^
    --name resize1200 ^
    resize1200.py

if errorlevel 1 (
    echo.
    echo Build FAILED.
    pause
    exit /b 1
)

echo.
echo Build complete.
echo Executable: %~dp0dist\resize1200.exe
echo.
echo To install the context menu entry, double-click dist\resize1200.exe
echo (or run it with --install).
echo.
pause
