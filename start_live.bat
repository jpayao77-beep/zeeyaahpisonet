@echo off
title Zeeyaah Pisonet - Online Repair Appointment Server
cd /d "%~dp0"

echo [1/3] Checking Python & Flask...
python -m pip show flask >nul 2>&1 || python -m pip install flask

echo [2/3] Starting Local Appointment Server on http://localhost:5000 ...
start "Zeeyaah Flask Server" cmd /k "python app.py"
timeout /t 2 /nobreak >nul

echo [3/3] Checking Cloudflare Tunnel for Public Internet URL...
where cloudflared >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing Cloudflare Tunnel...
    winget install --id Cloudflare.cloudflared -e --accept-source-agreements --accept-package-agreements
)

echo.
echo =====================================================================
echo  Copy the https://....trycloudflare.com link below to share online!
echo  Keep both windows open while accepting online bookings.
echo =====================================================================
echo.
cloudflared tunnel --url http://localhost:5000
pause
