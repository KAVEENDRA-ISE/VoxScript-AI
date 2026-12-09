@echo off
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=..\voxscript\.venv\Scripts\python.exe"
if not exist "%PY%" (
 echo Missing Python environment. Install requirements in .venv first.
 pause
 exit /b 1
)
if not exist .env (
 echo Copy your original .env into this directory to connect to Neon.
 pause
 exit /b 1
)
"%PY%" -m uvicorn backend.main:app --env-file .env --port 7860
pause
