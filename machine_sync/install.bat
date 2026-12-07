@echo off
cd /d "%~dp0"
echo === Bonjour Attendance Sync - setup ===
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Install it from python.org ^(tick "Add Python to PATH" and "Install for all users"^), then run this file again.
  pause & exit /b
)
python -m pip install pyzk requests
if not exist config.json copy config.example.json config.json
echo.
echo Notepad will open config.json. Fill in the machine IP and your secret key, save and close it.
notepad config.json
echo.
echo Testing the connection...
python sync.py
echo.
echo If the lines above say OK, press any key to schedule automatic sync every 10 minutes.
echo If they say FAILED, close this window and read README.txt (Troubleshooting).
pause
for /f "delims=" %%i in ('where python') do (set PY=%%i & goto found)
:found
schtasks /create /tn "Bonjour Attendance Sync" /tr "\"%PY%\" \"%~dp0sync.py\"" /sc minute /mo 10 /ru SYSTEM /f
echo.
echo Done. The sync will now run every 10 minutes, even after a restart.
pause
