[Setup]
AppId=AI-Camera-Object-Tracker
AppName=ARGUS Vision
AppPublisher=ARGUS Intelligence
AppVersion=1.0.0.1
DefaultDirName={localappdata}\Programs\AI Camera Object Tracker
DefaultGroupName=ARGUS Vision
PrivilegesRequired=lowest
OutputDir=installer-output
OutputBaseFilename=ARGUS-Vision-1.0.0.1-Branding-Preview-Setup
SetupIconFile=app.ico
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\ARGUS Vision.exe
[Files]
Source: "dist\ARGUS Vision\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"
[InstallDelete]
Type: files; Name: "{app}\AI Camera Object Tracker.exe"
Type: files; Name: "{autodesktop}\AI Camera Object Tracker.lnk"
[Icons]
Name: "{group}\ARGUS Vision"; Filename: "{app}\ARGUS Vision.exe"
Name: "{autodesktop}\ARGUS Vision"; Filename: "{app}\ARGUS Vision.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\ARGUS Vision.exe"; Description: "Launch ARGUS Vision"; Flags: nowait postinstall skipifsilent
