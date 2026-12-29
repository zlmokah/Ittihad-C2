@echo off
title IttihadC2 Setup

where python
if errorlevel 1 (
    pause
    exit /b 1
)

python -m pip install --upgrade pip
python -m pip install pyinstaller psutil pillow pycryptodome pyaes opencv-python pywin32

cd /d "%~dp0IttihadC2"
python server.py
pause