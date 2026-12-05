@echo off
setlocal
rem Bagikan Anitopia ke teman untuk dicoba di HP atau laptop lain.
rem Klik dua kali file ini dari folder project, lalu pilih caranya.
cd /d "%~dp0"
title Anitopia - bagikan ke teman

if not exist "venv\Scripts\python.exe" (
  echo [!] Folder venv belum ada. Jalankan dulu di terminal folder ini:
  echo     python -m venv venv
  echo     venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)
if not exist ".env" (
  echo [!] File .env belum ada. Salin .env.example menjadi .env lalu isi password PostgreSQL.
  pause
  exit /b 1
)

echo.
echo  Cara berbagi:
echo    1. Teman tersambung ke Wi-Fi yang sama dengan laptop ini
echo    2. Link publik lewat Cloudflare Tunnel (teman bisa di mana saja)
echo.
choice /c 12 /n /m " Pilih 1 atau 2: "
if errorlevel 2 goto publik

:wifi
set "IP="
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1).IPv4Address.IPAddress"`) do set "IP=%%i"
if not defined IP set "IP=ALAMAT-IP-LAPTOP"
echo.
echo  ================================================================
echo   Buka di HP teman:  http://%IP%:8000
echo   Di laptop ini:     http://127.0.0.1:8000
echo  ================================================================
echo   Kalau muncul jendela Windows Firewall, centang "Private networks"
echo   lalu klik Allow. Tekan Ctrl+C di jendela ini untuk berhenti.
echo.
"venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8000
goto selesai

:publik
where cloudflared >nul 2>nul
if errorlevel 1 (
  echo.
  echo [!] cloudflared belum terpasang. Memasang lewat winget...
  winget install --id Cloudflare.cloudflared -e --accept-source-agreements --accept-package-agreements
  echo.
  echo  Selesai memasang. Tutup jendela ini, lalu jalankan bagikan.bat lagi.
  pause
  exit /b 0
)
start "Anitopia server" "venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
timeout /t 4 /nobreak >nul
echo.
echo  ================================================================
echo   Tunggu baris "Your quick Tunnel has been created" di bawah.
echo   Link https://....trycloudflare.com di bawahnya adalah link untuk
echo   teman. Link berubah setiap kali file ini dijalankan.
echo   Siapa pun yang punya link bisa membuka dan menghapus riwayat,
echo   jadi bagikan ke teman saja dan tutup setelah selesai (Ctrl+C).
echo  ================================================================
echo.
cloudflared tunnel --url http://localhost:8000 --no-autoupdate
taskkill /fi "WINDOWTITLE eq Anitopia server*" >nul 2>nul

:selesai
endlocal
