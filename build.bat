@echo off
REM Build a standalone Windows executable using PyInstaller.
REM Output: dist\A4PhotoPDF.exe (single-file, no console window)

setlocal
cd /d "%~dp0"

echo === Cleaning previous build artifacts ===
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist A4PhotoPDF.spec del /q A4PhotoPDF.spec

echo === Running PyInstaller ===
python -m PyInstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name "A4PhotoPDF" ^
    --collect-all tkinterdnd2 ^
    app.py

if errorlevel 1 (
    echo.
    echo BUILD FAILED.
    exit /b 1
)

echo.
echo === Build complete ===
echo Output: %cd%\dist\A4PhotoPDF.exe
endlocal
