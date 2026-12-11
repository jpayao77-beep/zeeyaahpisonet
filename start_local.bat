@echo off
title Zeeyaah Pisonet - Localhost Repair Appointment Server
cd /d "%~dp0"
python -m pip show flask >nul 2>&1 || python -m pip install flask
python app.py
pause
