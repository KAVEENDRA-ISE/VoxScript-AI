@echo off
cd /d "%~dp0..\frontend"
call npm ci
if errorlevel 1 exit /b 1
call npm run build
