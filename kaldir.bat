@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo KeepGoingWell arka plan islemi ve Windows baslangic kaydi kaldirilacak.
set /p ONAY=Devam etmek istiyor musunuz? (E/H): 
if /I not "%ONAY%"=="E" (
    echo Islem iptal edildi.
    pause
    exit /b 0
)

echo.
echo [1/3] Calisan uygulama durduruluyor...
taskkill /F /IM KeepGoingWell.exe >nul 2>nul
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object { $_.CommandLine -like '*main.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>nul

echo [2/3] Windows otomatik baslatma kaydi siliniyor...
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "KeepGoingWell" /f >nul 2>nul
del /f /q "%AppData%\Microsoft\Windows\Start Menu\Programs\Startup\KeepGoingWell*.lnk" >nul 2>nul

echo [3/3] Gecici durum dosyalari temizleniyor...
if exist "state.json" del /f /q "state.json" >nul 2>nul

echo.
echo Kaldirma tamamlandi! Uygulama artik arka planda calismayacak ve Windows ile baslamayacak.
echo Videolarinizi korumak icin klasor silinmedi; isterseniz artik bu klasoru silebilirsiniz.
pause
