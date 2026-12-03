@echo off
pushd "%~dp0"
wsl.exe -d Ubuntu-24.04 -u root --exec flock -n -E 75 /opt/opents-riscv-20261130/prehardware.lock bash ./support/run-complete-gate.sh
set "lab_result=%ERRORLEVEL%"
if "%lab_result%"=="0" if exist "%~dp0.local\prehardware-latest\report.html" start "" "%~dp0.local\prehardware-latest\report.html"
if "%lab_result%"=="75" echo A pre-hardware test run is already in progress.
if not "%lab_result%"=="0" if not "%lab_result%"=="75" echo Tests did not pass or could not start. Check the console and .local\prehardware-latest\report.html.
if not "%lab_result%"=="0" pause
popd
exit /b %lab_result%
