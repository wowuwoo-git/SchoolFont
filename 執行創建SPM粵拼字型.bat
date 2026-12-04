@echo off
chcp 65001 >nul
title SPM Jyutping Font Builder v2.800

echo ========================================================
echo   SPM Jyutping Dual-Color Font Builder v2.800
echo   Hong Chi Shiu Pong Morninghope School
echo ========================================================
echo.

set "TARGET_DIR=C:\Users\wowuw\OneDrive\Desktop\SchoolFont"
set "WORK_DIR="

if exist "%TARGET_DIR%\build_spm_jyutping.py" (
    set "WORK_DIR=%TARGET_DIR%"
) else if exist "%~dp0build_spm_jyutping.py" (
    set "WORK_DIR=%~dp0"
)

if "%WORK_DIR%"=="" (
    echo [ERROR] Cannot find build_spm_jyutping.py in:
    echo         %TARGET_DIR%
    echo Please place this .bat file inside your SchoolFont folder.
    echo.
    pause
    exit /b 1
)

cd /d "%WORK_DIR%"
echo [1/2] Working directory: %CD%
echo [2/2] Running build_spm_jyutping.py, please wait...
echo --------------------------------------------------------
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    py build_spm_jyutping.py
) else (
    python build_spm_jyutping.py
)

echo.
echo --------------------------------------------------------
if %errorlevel%==0 (
    echo [DONE] v2.800 fonts and iOS offline HTML generated!
    echo        Tip: Close Word completely, then right-click .ttf
    echo        and select "Install for all users".
) else (
    echo [WARNING] Build failed. Please check the error above.
)

echo.
pause