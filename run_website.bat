@echo off
rem Start the website and open it in the browser. Needs Python 3.11 or newer.
rem Use "run_website.bat --network" to let phones on the same Wi-Fi open it too.
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv || goto failed
.venv\Scripts\python.exe -c "import flask, waitress" 2>nul || .venv\Scripts\python.exe -m pip install -q -r requirements-web.txt || goto failed
.venv\Scripts\python.exe -m campus_parking.web %*
exit /b
:failed
echo The website could not start. Check that Python 3.11 or newer is installed.
pause
exit /b 1
