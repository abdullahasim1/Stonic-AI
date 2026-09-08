@echo off
REM =========================================================
REM BUILD SCRIPT - Jarvis AI Command Center (Windows)
REM =========================================================

echo ========================================
echo   JARVIS AI - WINDOWS BUILDER
echo ========================================
echo.

REM Check if npm is installed
where npm >nul 2>nul
if %errorlevel% neq 0 (
    echo ERROR: npm is not installed. Install Node.js first.
    exit /b 1
)

REM Install dependencies
echo [1/3] Installing dependencies...
call npm install

echo.
echo [2/3] Building for Windows...
echo.

REM Build based on argument
set BUILD_TARGET=%1
if "%BUILD_TARGET%"=="" set BUILD_TARGET=current

if "%BUILD_TARGET%"=="win" (
    echo Building for Windows (NSIS installer + portable)...
    call npm run dist:win
) else if "%BUILD_TARGET%"=="all" (
    echo Building for ALL platforms...
    call npm run dist:all
) else (
    echo Building for current platform...
    call npm run dist
)

echo.
echo [3/3] Build complete!
echo.
echo Output files are in: .\dist\
echo.

REM List built files
if exist "dist" (
    dir /b dist\
)

pause
