@echo off
rem Test, then build release\SmartCampusParking.zip. Needs Python 3.11 or newer.
setlocal
cd /d "%~dp0"
rem Prefer the Windows launcher: "python" may be another program's copy, such as MSYS2.
set CREATE=python
where py >nul 2>nul && set CREATE=py -3
if not exist .venv\Scripts\python.exe %CREATE% -m venv --clear .venv || exit /b 1
set PY="%~dp0.venv\Scripts\python.exe"
%PY% -m pip install -q -r requirements-dev.txt || exit /b 1
%PY% -m pytest -q || exit /b 1
%PY% -m PyInstaller packaging\parking.spec --noconfirm --distpath release --workpath "%TEMP%\SmartCampusParking-build" || exit /b 1
cd release
%PY% -m zipfile -c SmartCampusParking.zip SmartCampusParking || exit /b 1
echo.
echo Done: release\SmartCampusParking\SmartCampusParking.exe
