[Setup]
AppId=CollectIQ.Desktop.RC
AppName=CollectIQ
AppVersion=1.0 RC1
AppPublisher=Shafan Z.
DefaultDirName={localappdata}\Programs\CollectIQ
PrivilegesRequired=lowest
OutputDir=..\..\release
OutputBaseFilename=CollectIQ_Setup
SetupIconFile=..\..\src\collectiq\resources\icons\CollectIQ.ico
UninstallDisplayIcon={app}\CollectIQ.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes

[Files]
Source: "..\..\dist\CollectIQ\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\src\collectiq\resources\samples\*"; DestDir: "{app}\samples"; Flags: ignoreversion
Source: "..\..\docs\USER_GUIDE.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\CollectIQ"; Filename: "{app}\CollectIQ.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\CollectIQ"; Filename: "{app}\CollectIQ.exe"; WorkingDir: "{app}"
Name: "{userprograms}\CollectIQ samples"; Filename: "{app}\samples"

[Run]
Filename: "{app}\CollectIQ.exe"; Description: "Open CollectIQ"; Flags: nowait postinstall skipifsilent
