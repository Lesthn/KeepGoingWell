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
echo HATA: Gecerli bir Python kurulumu bulunamadi!
pause
exit /b 1

:found
echo Kullanilan Python: %PY%
"%PY%" -m pip install -r requirements.txt pyinstaller
"%PY%" -m PyInstaller --onefile --noconsole --name KeepGoingWell --icon icon.ico --add-data "icon.ico;." --version-file version_info.txt main.py
echo.
if exist "dist\KeepGoingWell.exe" (
    echo Tamamlandi! dist\KeepGoingWell.exe olusturuldu.
) else (
    echo HATA: EXE olusturulamadi. Yukaridaki hata mesajini kontrol edin.
)
pause
