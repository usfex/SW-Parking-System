@echo off
rem Start the website and open it in the browser. Needs Python 3.11 or newer.
rem Use "run_website.bat --network" to let phones on the same Wi-Fi open it too.
setlocal
cd /d "%~dp0"
rem Prefer the Windows launcher: "python" may be another program's copy, such as MSYS2.
set CREATE=python
where py >nul 2>nul && set CREATE=py -3
if not exist .venv\Scripts\python.exe %CREATE% -m venv --clear .venv || goto failed
.venv\Scripts\python.exe -c "import flask, waitress" 2>nul || .venv\Scripts\python.exe -m pip install -q -r requirements-web.txt || goto failed
.venv\Scripts\python.exe -m campus_parking.web %*
exit /b
:failed
echo The website could not start. Check that Python 3.11 or newer is installed.
pause
exit /b 1
