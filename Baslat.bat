@echo off
setlocal
cd /d "%~dp0"
set "ROOT=%CD%"
set "PY=%ROOT%\backend\.venv\Scripts\python.exe"
title GreenField Baslatici
if not exist "%PY%" (
    echo HATA: backend\.venv bulunamadi. Once README kurulumunu tamamlayin.
    goto fail
)
if not exist "%ROOT%\backend\.env" (
    echo HATA: backend\.env bulunamadi.
    goto fail
)
if not exist "%ROOT%\frontend\index.html" (
    echo HATA: Baslat.bat dosyasini proje ana klasorune koyun.
    goto fail
)
powershell -NoProfile -Command "if (Test-NetConnection 127.0.0.1 -Port 5432 -InformationLevel Quiet -WarningAction SilentlyContinue) { exit 0 } else { exit 1 }"
if errorlevel 1 (
    echo HATA: PostgreSQL 5432 portuna ulasilamiyor. PostgreSQL servisini baslatin.
    goto fail
)
echo PostgreSQL portu acik.
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
if errorlevel 1 (
    start "GreenField Backend" /D "%ROOT%\backend" cmd /k ""%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --loop asyncio:SelectorEventLoop"
) else (
    echo Port 8000 zaten kullanimda. Mevcut sunucu kontrol edilecek.
)
powershell -NoProfile -Command "for ($i=0; $i -lt 30; $i++) { try { $r=Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 2; if ($r.durum -eq 'ok') { exit 0 } } catch {} ; Start-Sleep -Seconds 1 }; exit 1"
if errorlevel 1 (
    echo HATA: Backend saglik kontrolu basarisiz. Backend penceresindeki hatayi inceleyin.
    goto fail
)
echo Backend hazir.
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 5500 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
if errorlevel 1 (
    start "GreenField Frontend" /D "%ROOT%\frontend" cmd /k ""%PY%" -m http.server 5500 --bind 127.0.0.1"
) else (
    echo Port 5500 zaten kullanimda. Mevcut sunucu kontrol edilecek.
)
powershell -NoProfile -Command "for ($i=0; $i -lt 15; $i++) { try { $r=Invoke-WebRequest 'http://127.0.0.1:5500/index.html' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200 -and $r.Content -match 'GreenField') { exit 0 } } catch {}; Start-Sleep -Seconds 1 }; exit 1"
if errorlevel 1 (
    echo HATA: Frontend kontrolu basarisiz. Frontend penceresini inceleyin.
    goto fail
)
start "" "http://127.0.0.1:5500/index.html"
echo GreenField hazir. Backend ve Frontend pencerelerini acik birakin.
timeout /t 3 /nobreak >nul
exit /b 0
:fail
pause
exit /b 1
