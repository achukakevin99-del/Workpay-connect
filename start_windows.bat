@echo off
cd /d "%~dp0"
if not exist backend\app.py (echo Please extract the whole zip first, then run this file again. & pause & exit /b 1)
if not exist venv\Scripts\python.exe python -m venv venv
if not exist venv\Scripts\python.exe (echo Python was not found. Install Python 3.10 or newer and tick "Add to PATH". & pause & exit /b 1)
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo Package installation failed. Check your internet connection. & pause & exit /b 1)
if not exist database\workpay.db venv\Scripts\python.exe backend\init_db.py --sample
echo.
echo Open http://127.0.0.1:5000 in your browser. Keep this window open.
start "" http://127.0.0.1:5000
venv\Scripts\python.exe backend\app.py
pause
