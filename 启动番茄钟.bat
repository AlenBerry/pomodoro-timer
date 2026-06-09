@echo off
cd /d "%~dp0"
start "" pythonw "%~dp0pomodoro_timer.py"
if errorlevel 1 (
    start "" py "%~dp0pomodoro_timer.py"
)
