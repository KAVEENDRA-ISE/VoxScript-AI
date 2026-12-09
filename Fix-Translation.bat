@echo off
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=..\voxscript\.venv\Scripts\python.exe"
if not exist "%PY%" (
 echo Python environment missing. Run python repair_translation.py in your activated terminal.
 exit /b 1
)
"%PY%" -m pip install "sentencepiece>=0.2,<1" || exit /b 1
"%PY%" -u repair_translation.py
