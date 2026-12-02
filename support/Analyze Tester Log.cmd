@echo off
if "%~1"=="" (
  echo Drag the tester's startup log onto this file to create a readable summary.
  pause
  exit /b 2
)
python "%~dp0analyze_tester_log.py" "%~1" --output "%~1.summary.txt"
if errorlevel 1 (
  echo The summary could not be created. Check the file path and Python installation.
  pause
  exit /b 1
)
start "" "%~1.summary.txt"
