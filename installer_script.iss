[Setup]
; NOTE: The value of AppId uniquely identifies this application. Do not use the same AppId value in installers for other applications.
; (To generate a new GUID, click Tools | Generate GUID inside the IDE.)
AppId={{D1A2B3C4-E5F6-4A5B-8C7D-9E0F1A2B3C4D}
AppName=Eka Record App
AppVersion=1.0
AppPublisher=Eka Hospital
DefaultDirName={autopf}\EkaRecord
DisableProgramGroupPage=yes
; The folder where the setup.exe will be saved
OutputDir=Output
OutputBaseFilename=EkaRecord_Setup
SetupIconFile=assets\icon.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Include everything from the PyInstaller dist directory
Source: "dist\EkaRecord\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Include config.json explicitly if needed, but PyInstaller already bundled it in dist\EkaRecord\config.json
; Source: "config.json"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Eka Record App"; Filename: "{app}\EkaRecord.exe"
Name: "{autoprograms}\Uninstall Eka Record App"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Eka Record App"; Filename: "{app}\EkaRecord.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\EkaRecord.exe"; Description: "{cm:LaunchProgram,Eka Record App}"; Flags: nowait postinstall skipifsilent
