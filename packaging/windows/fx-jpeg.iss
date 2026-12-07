; Single-file Windows installer: double-click, allow, done.
; Built by .github/workflows/build.yml: ISCC /DVersion=x.y.z packaging\windows\fx-jpeg.iss
[Setup]
AppId=ro.fxstudio.fxjpeg
AppName=FX JPEG
AppVersion={#Version}
AppPublisher=FxStudio.ro
AppPublisherURL=https://github.com/ionix2727/fx-jpeg
DefaultDirName={autopf}\FX JPEG
; Nothing to choose, so no pages to click through.
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
WizardStyle=modern
SetupIconFile=..\..\assets\icon.ico
UninstallDisplayIcon={app}\FX JPEG.exe
OutputDir=..\..\dist
OutputBaseFilename=FX-JPEG-{#Version}-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; The in-app updater starts this while FX JPEG is still open.
CloseApplications=yes

[Files]
Source: "..\..\dist\FX JPEG\*"; DestDir: "{app}"; Excludes: "setup.bat"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\FX JPEG"; Filename: "{app}\FX JPEG.exe"
Name: "{autodesktop}\FX JPEG"; Filename: "{app}\FX JPEG.exe"

; Clear what an earlier setup.bat installation (or older version) left behind.
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: files; Name: "{app}\uninstall.bat"
Type: files; Name: "{app}\setup.bat"
Type: filesandordirs; Name: "{commonprograms}\FX JPEG"

[Registry]
Root: HKLM; Subkey: "SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\FX JPEG"; Flags: deletekey dontcreatekey

[Run]
Filename: "{app}\FX JPEG.exe"; Description: "{cm:LaunchProgram,FX JPEG}"; Flags: nowait postinstall skipifsilent
