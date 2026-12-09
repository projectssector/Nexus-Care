; Nexus Care installer (Inno Setup 6). Build with build.ps1 in the repo root.
#define AppVer "1.0.0"
#define AppExe "NexusCare.exe"

[Setup]
AppId={{B7C2E4A1-5D3F-4C8A-9E21-6A0F1D7B3C58}
AppName=Nexus Care
AppVersion={#AppVer}
AppPublisher=Nexus Care
DefaultDirName={autopf}\Nexus Care
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=NexusCare-Setup-{#AppVer}
SetupIconFile=..\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName=Nexus Care
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=no

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
Name: startup; Description: "Start Nexus Care when I sign in (runs quietly in the tray)"

[Files]
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Nexus Care"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\Nexus Care"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "NexusCare"; ValueData: """{app}\{#AppExe}"" --tray"; Tasks: startup; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch Nexus Care"; Flags: nowait postinstall

[Code]
// Ask a running copy to exit cleanly (it restores the screen colours), then force it if it ignored us.
procedure StopApp(Dir: String);
var R: Integer;
begin
  if FileExists(Dir + '\{#AppExe}') then begin
    Exec(Dir + '\{#AppExe}', '--quit', '', SW_HIDE, ewWaitUntilTerminated, R);
    Sleep(2500);
  end;
  Exec('taskkill.exe', '/F /IM {#AppExe}', '', SW_HIDE, ewWaitUntilTerminated, R);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then StopApp(ExpandConstant('{app}'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then StopApp(ExpandConstant('{app}'));
end;
