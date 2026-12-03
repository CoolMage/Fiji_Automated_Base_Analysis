#ifndef AppVersion
  #error AppVersion must be supplied by the build command
#endif
#define AppName "Fiji Automated Base Analysis"
#define AppExe "FijiAutomatedBaseAnalysis.exe"

[Setup]
AppId={{B139930C-348D-43B9-B5C8-F3BE845A451A}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=SavvyKit
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\..\release
OutputBaseFilename=Fiji-Automated-Base-Analysis-{#AppVersion}-Setup-x64
SetupIconFile=..\..\fiji_automated_analysis\assets\savvykit.ico
UninstallDisplayIcon={app}\{#AppExe}
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=yes

[Files]
Source: "..\..\dist\FijiAutomatedBaseAnalysis\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
