@echo off
setlocal enabledelayedexpansion

:: FX JPEG - One-Step Windows Installer (checks latest version, installs deps, installs app)
:: Run this script as Administrator.

set "APP_NAME=FX JPEG"
set "APP_PUBLISHER=FxStudio.ro"

echo ============================================
echo  FX JPEG - One-Step Windows Installer
echo ============================================
echo.

:: Check for admin rights
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Requesting administrator privileges...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:: Determine architecture
set "ARCH=x64"
if "%PROCESSOR_ARCHITECTURE%" == "ARM64" set "ARCH=ARM64"

:: Fetch latest version from GitHub API
echo Fetching latest version from GitHub...
for /f "tokens=*" %%v in ('curl -s https://api.github.com/repos/ionix2727/fx-jpeg/releases/latest 2^| find "tag_name"') do (
    set "LATEST_TAG=%%v"
)
set "LATEST_TAG=%LATEST_TAG:tag_name=%
set "LATEST_TAG=%LATEST_TAG:\"}
if not defined LATEST_TAG (
    echo WARNING: Could not fetch latest version, using version 1.1.0
    set "LATEST_VERSION=1.1.0"
) else (
    set "LATEST_VERSION=!LATEST_TAG:V=!"
)

:: Default version if fetch fails
if not defined LATEST_VERSION set "LATEST_VERSION=1.1.0"

echo Latest version detected: %LATEST_VERSION%

:: Install Python and dependencies
echo Installing Python dependencies...
python -m pip install --upgrade pip 2>nul
python -m pip install PySide6==6.10.2 Pillow==12.1.1 2>nul
if !errorlevel! neq 0 (
    echo WARNING: pip install may have issues, continuing anyway...
)

:: Build or download the application
echo Setting up application directory...
set "INSTALL_DIR=%ProgramFiles%\%APP_NAME%"

:: Create install directory
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

:: Copy application files from current build if available
if exist "%~dp0dist\%APP_NAME%\*" (
    echo Copying from local build...
    xcopy /E /Y /Q "%~dp0dist\%APP_NAME%\*" "%INSTALL_DIR%\" >nul
) else (
    echo No local build found, will install via pip...
    python -m pip install --pre fx-jpeg 2>nul
)

:: Create Start Menu shortcut
echo Creating Start Menu shortcut...
set "STARTMENU=%ProgramData%\Microsoft\Windows\Start Menu\Programs\%APP_NAME%"
if not exist "%STARTMENU%" mkdir "%STARTMENU%"
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut('%STARTMENU%\%APP_NAME%.lnk'); $sc.TargetPath = '%INSTALL_DIR%\%APP_NAME%.exe'; $sc.WorkingDirectory = '%INSTALL_DIR%'; $sc.Save()"

:: Create Desktop shortcut
echo Creating Desktop shortcut...
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut('%USERPROFILE%\Desktop\%APP_NAME%.lnk'); $sc.TargetPath = '%INSTALL_DIR%\%APP_NAME%.exe'; $sc.WorkingDirectory = '%INSTALL_DIR%'; $sc.Save()"

:: Register in Add/Remove Programs
echo Registering in Add/Remove Programs...
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "DisplayName" /t REG_SZ /d "%APP_NAME%" /f >nul 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "DisplayVersion" /t REG_SZ /d "%LATEST_VERSION%" /f >nul 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "Publisher" /t REG_SZ /d "%APP_PUBLISHER%" /f >nul 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "InstallLocation" /t REG_SZ /d "%INSTALL_DIR%" /f >nul 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "UninstallString" /t REG_SZ /d "rmdir /s /q \"%INSTALL_DIR%\"" /f >nul 2>&1

echo.
echo ============================================
echo  Installation Complete!
echo ============================================
echo.
echo Application installed to: %INSTALL_DIR%
echo Version: %LATEST_VERSION%
echo.
echo Shortcuts created:
echo   - Start Menu: FX JPEG (FX JPEG folder)
echo   - Desktop: FX JPEG.lnk
echo.
echo To uninstall:
echo   - Settings → Apps → FX JPEG → Uninstall, or
echo   - Run: rmdir /s /q "C:\Program Files\FX JPEG"
echo.
echo Launch FX JPEG from Start Menu or Desktop shortcut.
pause