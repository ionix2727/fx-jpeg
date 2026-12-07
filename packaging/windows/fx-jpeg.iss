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
; Python, Qt and the engines are inside the package: only the system itself can be missing.
MinVersion=10.0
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

[UninstallDelete]
Type: files; Name: "{app}\selftest.log"

; Run every compression level once with the installed files and say so if one fails.
[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  Log: String;
begin
  if CurStep <> ssPostInstall then
    exit;
  Log := ExpandConstant('{app}\selftest.log');
  DeleteFile(Log);
  WizardForm.StatusLabel.Caption := 'Checking the installation...';
  if not Exec(ExpandConstant('{app}\FX JPEG.exe'), '--self-test "' + Log + '"', '', SW_HIDE,
              ewWaitUntilTerminated, Code) or (Code <> 0) then
    SuppressibleMsgBox('FX JPEG was installed, but its self-check failed.' + #13#10 + 'Details: ' + Log,
                       mbError, MB_OK, IDOK);
end;

[Run]
Filename: "{app}\FX JPEG.exe"; Description: "{cm:LaunchProgram,FX JPEG}"; Flags: nowait postinstall skipifsilent
