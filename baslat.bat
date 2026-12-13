@echo off
cd /d "%~dp0"
set "PY="
py -c "import sys" >nul 2>nul && set "PY=py"
if defined PY goto :found
python -c "import sys" >nul 2>nul && set "PY=python"
if defined PY goto :found
if exist "%LocalAppData%\Python\pythoncore-3.14-64\python.exe" set "PY=%LocalAppData%\Python\pythoncore-3.14-64\python.exe"
if defined PY goto :found
for /d %%D in ("%LocalAppData%\Python\pythoncore-*") do (
    if exist "%%D\python.exe" set "PY=%%D\python.exe"
)
if defined PY goto :found
echo Python bulunamadi!
pause
exit /b 1

:found
"%PY%" -c "import PySide6" >nul 2>nul || "%PY%" -m pip install -r requirements.txt
for %%I in ("%PY%") do set "PYDIR=%%~dpI"
if exist "%PYDIR%pythonw.exe" (
    start "" "%PYDIR%pythonw.exe" main.py
) else (
    start "" pythonw main.py
)
