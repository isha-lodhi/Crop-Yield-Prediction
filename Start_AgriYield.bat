@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found at .venv\Scripts\python.exe
    pause
    exit /b 1
)

if not exist "model.pkl" (
    echo model.pkl not found. Training model first...
    ".venv\Scripts\python.exe" train_model.py
)

REM Check if port 5000 is already listening; if not, start Flask in a separate window
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
if errorlevel 1 (
    echo Starting AgriYield Flask server on http://127.0.0.1:5000 ...
    start "AgriYield Server" /min cmd /c ""%~dp0.venv\Scripts\python.exe" "%~dp0app.py""
    powershell -NoProfile -Command "for ($i=0; $i -lt 30; $i++) { try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5000/' -TimeoutSec 2; if ($r.StatusCode -eq 200) { break } } catch {}; Start-Sleep -Milliseconds 500 }"
)

REM Open in Google Chrome (falls back to default browser if chrome is not found)
where chrome >nul 2>&1
if %errorlevel%==0 (
    start "" chrome "http://127.0.0.1:5000"
) else if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" "http://127.0.0.1:5000"
) else if exist "%LocalAppData%\Google\Chrome\Application\chrome.exe" (
    start "" "%LocalAppData%\Google\Chrome\Application\chrome.exe" "http://127.0.0.1:5000"
) else (
    start "" "http://127.0.0.1:5000"
)
