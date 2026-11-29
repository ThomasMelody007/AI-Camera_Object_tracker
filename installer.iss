[Setup]
AppId=AI-Camera-Object-Tracker
AppName=AI Camera Object Tracker
AppVersion=1.0.0.1
DefaultDirName={localappdata}\Programs\AI Camera Object Tracker
DefaultGroupName=AI Camera Object Tracker
PrivilegesRequired=lowest
OutputDir=installer-output
OutputBaseFilename=AI-Camera-Object-Tracker-1.0.0.1-Setup
SetupIconFile=app.ico
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\AI Camera Object Tracker.exe
[Files]
Source: "dist\AI Camera Object Tracker\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"
[Icons]
Name: "{group}\AI Camera Object Tracker"; Filename: "{app}\AI Camera Object Tracker.exe"
Name: "{autodesktop}\AI Camera Object Tracker"; Filename: "{app}\AI Camera Object Tracker.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\AI Camera Object Tracker.exe"; Description: "Launch AI Camera Object Tracker"; Flags: nowait postinstall skipifsilent
