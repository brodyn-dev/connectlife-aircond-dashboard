@echo off
cd /d "%~dp0"
if not exist "%LOCALAPPDATA%\ConnectLife" mkdir "%LOCALAPPDATA%\ConnectLife"
"venv\Scripts\pythonw.exe" app.py >> "%LOCALAPPDATA%\ConnectLife\dashboard.log" 2>&1
