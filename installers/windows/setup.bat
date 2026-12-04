@echo off
setlocal enabledelayedexpansion

:: FX JPEG - One-Step Windows Installer (no Inno Setup required)
:: Run this script from the extracted folder or project root.

set "APP_NAME=FX JPEG"
set "APP_VERSION=1.1.0"
set "INSTALL_DIR=%ProgramFiles%\%APP_NAME%"

echo ============================================
echo  FX JPEG %APP_VERSION% - Windows Installer
echo ============================================
echo.

:: Check for admin rights
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Requesting administrator privileges...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:: Find project root
set "PROJECT_ROOT=%~dp0"
if not exist "%PROJECT_ROOT%scripts\build.py" (
    set "PROJECT_ROOT=%~dp0..\.."
)
if not exist "%PROJECT_ROOT%scripts\build.py" (
    echo ERROR: Cannot find project root. Run from project root or installers\windows\ folder.
    pause
    exit /b 1
)

:: Build if needed
if not exist "%PROJECT_ROOT%dist\%APP_NAME%\%APP_NAME%.exe" (
    echo Building application...
    cd /d "%PROJECT_ROOT%"
    python scripts\build.py
    if !errorlevel! neq 0 (
        echo ERROR: Build failed.
        pause
        exit /b 1
    )
)

:: Install
echo Installing to %INSTALL_DIR%...
if exist "%INSTALL_DIR%" rmdir /s /q "%INSTALL_DIR%"
mkdir "%INSTALL_DIR%"
xcopy /E /Y /Q "%PROJECT_ROOT%dist\%APP_NAME%\*" "%INSTALL_DIR%\" >nul

:: Create Start Menu shortcut
set "STARTMENU=%ProgramData%\Microsoft\Windows\Start Menu\Programs\%APP_NAME%"
if not exist "%STARTMENU%" mkdir "%STARTMENU%"
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut('%STARTMENU%\%APP_NAME%.lnk'); $sc.TargetPath = '%INSTALL_DIR%\%APP_NAME%.exe'; $sc.WorkingDirectory = '%INSTALL_DIR%'; $sc.Save()"

:: Create Desktop shortcut
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut('%USERPROFILE%\Desktop\%APP_NAME%.lnk'); $sc.TargetPath = '%INSTALL_DIR%\%APP_NAME%.exe'; $sc.WorkingDirectory = '%INSTALL_DIR%'; $sc.Save()"

:: Register in Add/Remove Programs
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "DisplayName" /t REG_SZ /d "%APP_NAME%" /f >nul
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "DisplayVersion" /t REG_SZ /d "%APP_VERSION%" /f >nul
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "Publisher" /t REG_SZ /d "FxStudio.ro" /f >nul
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "InstallLocation" /t REG_SZ /d "%INSTALL_DIR%" /f >nul
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%" /v "UninstallString" /t REG_SZ /d "rmdir /s /q \"%INSTALL_DIR%\"" /f >nul

echo.
echo Installation complete!
echo.
echo Launch: Start Menu ^> %APP_NAME% or Desktop shortcut
echo Uninstall: Settings ^> Apps ^> %APP_NAME% or run: rmdir /s /q "%INSTALL_DIR%"
echo.
pause