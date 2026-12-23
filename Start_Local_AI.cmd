@echo off
cd /d "%~dp0"
echo This installs local AI dependencies and downloads SmolLM2 on first use.
echo The model runs on your CPU. No API key needed.
python -m pip install -r api-requirements.txt torch==2.8.0 transformers==4.57.3
if errorlevel 1 goto done
set KAELIX_LOCAL=1
python -m src.llm.local
if errorlevel 1 goto done
start "" /b cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8765"
python -m uvicorn api.server:app --host 127.0.0.1 --port 8765
:done
pause
