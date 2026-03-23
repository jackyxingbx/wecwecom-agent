@echo off
cd /d "%~dp0"
py app.py --host 0.0.0.0 --port 443
pause
