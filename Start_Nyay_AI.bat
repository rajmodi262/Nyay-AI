@echo off
title Nyay AI Starter
color 0b

echo =========================================
echo       Starting Nyay AI Platform...
echo =========================================
echo.

echo [1/3] Installing dependencies...
pip install -r requirements.txt
echo.

echo [2/3] Launching local server...
:: Opens the server in a new window so this script can continue
start "Nyay AI Server" cmd /k "python server.py"

echo [3/3] Waiting for server to initialize...
:: Wait 3 seconds for the Flask server to spin up
timeout /t 3 /nobreak > NUL

echo Opening Nyay AI in your default browser...
start http://localhost:5000

echo.
echo Done! You can safely close this starter window.
echo (Leave the "Nyay AI Server" window open while you use the app)
timeout /t 3 > NUL
exit
