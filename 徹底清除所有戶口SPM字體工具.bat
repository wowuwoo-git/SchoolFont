@echo off
chcp 65001 >nul
title Clean All User Accounts SPM Fonts v2.800

net session >nul 2>&1
if %errorlevel% neq 0 (
  echo Requesting Administrator privileges to clean SPM fonts across all accounts...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

set "BAT_PATH=%~f0"
set "TEMP_PS1=%TEMP%\clean_spm_fonts_%RANDOM%.ps1"

powershell -NoProfile -Command "$lines = Get-Content -LiteralPath $env:BAT_PATH -Encoding UTF8; $idx = [Array]::IndexOf($lines, '###POWERSHELL_START###'); $lines[($idx+1)..($lines.Length-1)] | Set-Content -LiteralPath $env:TEMP_PS1 -Encoding UTF8"
powershell -NoProfile -ExecutionPolicy Bypass -File "%TEMP_PS1%"
del /f /q "%TEMP_PS1%" >nul 2>&1

echo.
pause
exit /b

###POWERSHELL_START###
REM ... existing code ...