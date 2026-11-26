@echo off
cd /d "%~dp0"
"venv\Scripts\pythonw.exe" app.py >> dashboard.log 2>&1
