@echo off
setlocal EnableExtensions DisableDelayedExpansion
title RetinaLab
pushd "%~dp0" || exit /b 1

if not exist "app.py" goto missing
if not exist "uv.lock" goto missing
if not exist "src\retinalab\dashboard.py" goto missing

set "PYTHONNOUSERSITE=1"
set "PYTHONHOME="
set "PYTHONPATH=%CD%\src"
set "UV_PROJECT_ENVIRONMENT=%CD%\.retinalab-win\env"
set "UV_PYTHON_INSTALL_DIR=%CD%\.retinalab-win\python"
set "UV_NO_MODIFY_PATH=1"
set "UV_NO_PROGRESS=1"
set "UV_EXE=.retinalab-win\uv.exe"
set "PY_EXE=.retinalab-win\env\Scripts\python.exe"
set "WINPS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"

echo RetinaLab - Windows x64
echo Ilk kurulum internet gerektirir. / First setup requires internet.
echo [1/3] Kurulum araci kontrol ediliyor... / Checking uv...
if not exist "%WINPS%" goto failed
"%WINPS%" -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
 "if ([Environment]::GetEnvironmentVariable('PROCESSOR_ARCHITECTURE') -ne 'AMD64' -and $env:PROCESSOR_ARCHITEW6432 -ne 'AMD64') {throw 'Windows x64 required'};" ^
 "$sha='6f6a56ca3972fb9cee588969bb47ae8578c8a19e484eb3cb6bea3aeaca8f4646';" ^
 "$dest=Join-Path (Get-Location) '.retinalab-win'; $exe=Join-Path $dest 'uv.exe';" ^
 "if ((Test-Path -LiteralPath $exe) -and (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -eq $sha) {exit 0};" ^
 "$tmp=Join-Path $env:TEMP ([guid]::NewGuid().ToString()); [void][IO.Directory]::CreateDirectory($tmp);" ^
 "try { $zip=Join-Path $tmp 'uv.zip'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
 "Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip' -OutFile $zip;" ^
 "if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f') {throw 'Invalid uv archive checksum'};" ^
 "Expand-Archive -LiteralPath $zip -DestinationPath $tmp; $src=Join-Path $tmp 'uv.exe';" ^
 "if ((Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash -ne $sha) {throw 'Invalid uv executable checksum'};" ^
 "[void][IO.Directory]::CreateDirectory($dest); Copy-Item -LiteralPath $src -Destination $exe -Force" ^
 "} finally {Remove-Item -LiteralPath $tmp -Recurse -Force}"
if errorlevel 1 goto failed

echo [2/3] Python ve paketler hazirlaniyor... / Preparing Python and dependencies...
"%UV_EXE%" sync --locked --managed-python --python 3.11 --no-dev --no-install-project
if errorlevel 1 goto failed

echo [3/3] RetinaLab baslatiliyor... / Starting RetinaLab...
if /i "%~1"=="--check" goto check
echo Durdurmak icin Ctrl+C. / Press Ctrl+C here to stop.
"%PY_EXE%" -m streamlit run app.py --server.address=127.0.0.1 --server.headless=false --server.showEmailPrompt=false
if errorlevel 1 goto failed
goto done

:check
"%PY_EXE%" -c "from pathlib import Path; from streamlit.testing.v1 import AppTest; app=AppTest.from_file(str(Path('app.py').resolve()),default_timeout=120).run(); assert not app.exception and not app.error and len(app.metric)==5, (app.exception,app.error); print('RetinaLab OK')"
if errorlevel 1 goto failed
:done
popd
exit /b 0

:missing
echo Tum ZIP dosyasini klasore cikarin. / Extract the entire ZIP first.
:failed
echo Baslatilamadi. Internet baglantisini ve klasor izinlerini kontrol edin.
echo Startup failed. Check the error above, internet access and folder permissions.
if /i not "%~1"=="--check" pause
popd
exit /b 1
