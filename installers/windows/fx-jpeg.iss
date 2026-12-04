; Inno Setup script for the Windows installer.
; Build: ISCC.exe /DAppVersion=1.1.0 installers\windows\fx-jpeg.iss
; Expects the PyInstaller output in dist\FX JPEG\.
#define AppName "FX JPEG"
#define AppPublisher "FxStudio.ro"
#define AppExe "FX JPEG.exe"

#ifndef AppVersion
  #define AppVersion "1.1.0"
#endif

[Setup]
AppId={{8E4C1F62-5B7A-4D2E-9C41-3A6F0B7D2E15}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://www.fxstudio.ro
AppSupportURL=https://github.com/ionix2727/fx-jpeg/issues
AppUpdatesURL=https://github.com/ionix2727/fx-jpeg/releases
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=FX-JPEG-{#AppVersion}-Windows-x64-Setup
SetupIconFile={#SourcePath}\..\..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile={#SourcePath}\..\..\NOTICE.md

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourcePath}\..\..\dist\{#AppName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
