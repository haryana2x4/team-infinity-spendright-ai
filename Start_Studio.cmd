@echo off
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import fastapi, uvicorn" >nul 2>nul
if errorlevel 1 (
  "%PY%" -m pip install -r api-requirements.txt
  if errorlevel 1 goto done
)
start "" /b cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8765"
"%PY%" -m uvicorn api.server:app --host 127.0.0.1 --port 8765
:done
pause
