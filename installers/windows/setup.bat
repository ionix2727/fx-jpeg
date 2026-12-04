@echo off
setlocal enabledelayedexpansion

:: FX JPEG - One-Step Windows Installer (copies the bundled app and registers it)
:: Run this script as Administrator; it asks for elevation itself when needed.
:: DEFAULT_VERSION is stamped by scripts/build.py.

set "APP_NAME=FX JPEG"
set "APP_PUBLISHER=FxStudio.ro"
set "DEFAULT_VERSION=1.1.0"
set "REPO=ionix2727/fx-jpeg"

:: /silent is passed by the in-app updater: no prompts, and the script waits for
:: the running app to close before it replaces the executable.
set "SILENT="
if /i "%~1"=="/silent" set "SILENT=1"
if /i "%~2"=="/silent" set "SILENT=1"

echo ============================================
echo  FX JPEG - One-Step Windows Installer
echo ============================================
echo.

:: Check for admin rights. The marker argument stops a relaunch loop if the
:: check itself fails on a hardened system.
if /i "%~1"=="elevated" goto installing
if /i "%~2"=="elevated" goto installing
fltmc >nul 2>&1
if %errorlevel% equ 0 goto installing
echo Requesting administrator privileges...
if defined SILENT (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '/silent','elevated' -Verb RunAs"
) else (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList 'elevated' -Verb RunAs"
)
exit /b
:installing

:: Only announce a newer release: this script always installs the version bundled with it.
set "LATEST_VERSION="
if not defined SILENT (
    echo Checking the latest release on GitHub...
    for /f "usebackq delims=" %%v in (`powershell -NoProfile -Command "try { (Invoke-RestMethod -Uri 'https://api.github.com/repos/%REPO%/releases/latest').tag_name.TrimStart('v') } catch { }" 2^>nul`) do set "LATEST_VERSION=%%v"
)

:: The in-app updater starts this script and then quits; give the process a
:: moment to disappear so xcopy can replace the locked executable.
call :wait_for_app

:: Replace a previous installation instead of copying over it: files that the
:: new version no longer ships would otherwise stay behind and break the app.
set "INSTALL_DIR=%ProgramFiles%\%APP_NAME%"
if exist "%INSTALL_DIR%" (
    echo Replacing the previous installation...
    rmdir /S /Q "%INSTALL_DIR%" >nul 2>&1
)
if exist "%INSTALL_DIR%" (
    echo ERROR: Could not replace "%INSTALL_DIR%". Close FX JPEG and run this again.
    pause
    exit /b 1
)
mkdir "%INSTALL_DIR%"
if not exist "%INSTALL_DIR%" (
    echo ERROR: Could not create "%INSTALL_DIR%".
    pause
    exit /b 1
)

:: Find the bundled application: next to this script (portable archive) or in dist/.
set "SOURCE_DIR="
if exist "%~dp0%APP_NAME%.exe" set "SOURCE_DIR=%~dp0"
if not defined SOURCE_DIR if exist "%~dp0dist\%APP_NAME%\%APP_NAME%.exe" set "SOURCE_DIR=%~dp0dist\%APP_NAME%\"
if not defined SOURCE_DIR if exist "%~dp0..\..\dist\%APP_NAME%\%APP_NAME%.exe" set "SOURCE_DIR=%~dp0..\..\dist\%APP_NAME%\"

if not defined SOURCE_DIR (
    echo ERROR: Application files were not found next to this script.
    echo Build the app first with: python scripts\build.py
    pause
    exit /b 1
)

echo Copying application from "!SOURCE_DIR!"...
xcopy /E /Y /Q "!SOURCE_DIR!*" "%INSTALL_DIR%" >nul
if errorlevel 1 (
    echo ERROR: Could not copy the application files to "%INSTALL_DIR%".
    pause
    exit /b 1
)

:: Shortcuts for every user, matching the elevated installation.
set "STARTMENU=%ProgramData%\Microsoft\Windows\Start Menu\Programs\%APP_NAME%"
if not exist "%STARTMENU%" mkdir "%STARTMENU%"
set "DESKTOP=%PUBLIC%\Desktop"

echo Creating shortcuts...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut('%STARTMENU%\%APP_NAME%.lnk'); $sc.TargetPath = '%INSTALL_DIR%\%APP_NAME%.exe'; $sc.WorkingDirectory = '%INSTALL_DIR%'; $sc.IconLocation = '%INSTALL_DIR%\%APP_NAME%.exe,0'; $sc.Save()"
if errorlevel 1 echo WARNING: Could not create the Start Menu shortcut.
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut('%DESKTOP%\%APP_NAME%.lnk'); $sc.TargetPath = '%INSTALL_DIR%\%APP_NAME%.exe'; $sc.WorkingDirectory = '%INSTALL_DIR%'; $sc.IconLocation = '%INSTALL_DIR%\%APP_NAME%.exe,0'; $sc.Save()"
if errorlevel 1 echo WARNING: Could not create the Desktop shortcut.

:: A real uninstaller: deleting the folder alone used to leave the shortcuts and
:: the Add/Remove Programs entry behind, pointing at nothing.
set "UNINSTALL_KEY=HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\%APP_NAME%"
set "UNINSTALLER=%INSTALL_DIR%\uninstall.bat"
echo Writing uninstaller...
> "%UNINSTALLER%" echo @echo off
>>"%UNINSTALLER%" echo :: Deleting from Program Files and HKLM needs elevation, and a batch
>>"%UNINSTALLER%" echo :: file never gets it on its own, so relaunch through UAC once.
>>"%UNINSTALLER%" echo if /i "%%~1"=="elevated" goto uninstall
>>"%UNINSTALLER%" echo fltmc ^>nul 2^>^&1
>>"%UNINSTALLER%" echo if %%errorlevel%% equ 0 goto uninstall
>>"%UNINSTALLER%" echo powershell -NoProfile -Command "Start-Process -FilePath '%%~f0' -ArgumentList 'elevated' -Verb RunAs"
>>"%UNINSTALLER%" echo exit /b
>>"%UNINSTALLER%" echo :uninstall
>>"%UNINSTALLER%" echo del "%STARTMENU%\%APP_NAME%.lnk" ^>nul 2^>^&1
>>"%UNINSTALLER%" echo rmdir "%STARTMENU%" ^>nul 2^>^&1
>>"%UNINSTALLER%" echo del "%DESKTOP%\%APP_NAME%.lnk" ^>nul 2^>^&1
>>"%UNINSTALLER%" echo reg delete "%UNINSTALL_KEY%" /f ^>nul 2^>^&1
>>"%UNINSTALLER%" echo start "" /min powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep 1; Remove-Item -LiteralPath '%INSTALL_DIR%' -Recurse -Force"
>>"%UNINSTALLER%" echo exit /b 0

:: Register in Add/Remove Programs
echo Registering in Add/Remove Programs...
reg add "%UNINSTALL_KEY%" /v "DisplayName" /t REG_SZ /d "%APP_NAME%" /f >nul 2>&1
reg add "%UNINSTALL_KEY%" /v "DisplayVersion" /t REG_SZ /d "%DEFAULT_VERSION%" /f >nul 2>&1
reg add "%UNINSTALL_KEY%" /v "Publisher" /t REG_SZ /d "%APP_PUBLISHER%" /f >nul 2>&1
reg add "%UNINSTALL_KEY%" /v "InstallLocation" /t REG_SZ /d "%INSTALL_DIR%" /f >nul 2>&1
reg add "%UNINSTALL_KEY%" /v "DisplayIcon" /t REG_SZ /d "%INSTALL_DIR%\%APP_NAME%.exe,0" /f >nul 2>&1
reg add "%UNINSTALL_KEY%" /v "UninstallString" /t REG_SZ /d "\"%UNINSTALLER%\"" /f >nul 2>&1
reg add "%UNINSTALL_KEY%" /v "NoModify" /t REG_DWORD /d 1 /f >nul 2>&1
reg add "%UNINSTALL_KEY%" /v "NoRepair" /t REG_DWORD /d 1 /f >nul 2>&1

echo.
echo ============================================
echo  Installation Complete!
echo ============================================
echo.
echo Application installed to: %INSTALL_DIR%
echo Version: %DEFAULT_VERSION%
echo.
echo Shortcuts created:
echo   - Start Menu: FX JPEG (FX JPEG folder)
echo   - Desktop: FX JPEG.lnk
echo.
echo To uninstall:
echo   - Settings -^> Apps -^> FX JPEG -^> Uninstall
echo.
if defined LATEST_VERSION if not "%LATEST_VERSION%"=="%DEFAULT_VERSION%" (
    echo A newer release is available: v%LATEST_VERSION%
    echo Download it from https://github.com/%REPO%/releases
    echo.
)
echo Launch FX JPEG from the Start Menu or the Desktop shortcut.
if not defined SILENT pause
exit /b 0

:wait_for_app
:: A silent install comes from a running FX JPEG; wait up to a minute for it to
:: exit so its executable is no longer locked.
if not defined SILENT exit /b 0
echo Waiting for FX JPEG to close...
for /l %%i in (1,1,60) do (
    tasklist /fi "IMAGENAME eq %APP_NAME%.exe" 2>nul | find /i "%APP_NAME%.exe" >nul
    if errorlevel 1 exit /b 0
    timeout /t 1 /nobreak >nul
)
echo WARNING: FX JPEG is still running; files it has open may not be replaced.
exit /b 0
