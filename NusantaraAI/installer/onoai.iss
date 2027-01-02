[Setup]
RedirectionGuard=no
AppId=NusaAI.OnoAI
AppName=OnoAI
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\OnoAI
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.19045
OutputDir=..\dist
OutputBaseFilename=OnoAI-Setup
SetupIconFile=..\desktop_ui\web\assets\brand\onoai.ico

[Files]
Source: "..\agent\*"; DestDir: "{app}\agent"; Excludes: "\.venv,\runtime,\knowledge_sources,\.env,\tests,__pycache__,*.pyc"; Flags: recursesubdirs ignoreversion
Source: "..\desktop_ui\*"; DestDir: "{app}\desktop_ui"; Excludes: "__pycache__,*.pyc"; Flags: recursesubdirs ignoreversion
Source: "..\blender_mcp\*"; DestDir: "{app}\blender_mcp"; Excludes: ".venv,.git,__pycache__"; Flags: recursesubdirs ignoreversion skipifsourcedoesntexist
Source: "setup.ps1"; DestDir: "{app}\installer"; Flags: ignoreversion
Source: "update.ps1"; DestDir: "{app}\installer"; Flags: ignoreversion
Source: "version.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#UvExe}"; DestDir: "{app}"; Flags: ignoreversion

[INI]
Filename: "{app}\installed.flag"; Section: "OnoAI"; Key: "installed"; String: "1"

[Registry]
; "Jalankan saat Windows menyala" dibuat dari Settings; di sini hanya dihapus saat uninstall
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "OnoAI"; Flags: dontcreatekey uninsdeletevalue

[Icons]
Name: "{autodesktop}\OnoAI"; Filename: "{app}\agent\.venv\Scripts\pythonw.exe"; Parameters: """{app}\desktop_ui\app_ui.py"""; WorkingDir: "{app}\desktop_ui"; IconFilename: "{app}\desktop_ui\web\assets\brand\onoai.ico"
Name: "{autoprograms}\OnoAI"; Filename: "{app}\agent\.venv\Scripts\pythonw.exe"; Parameters: """{app}\desktop_ui\app_ui.py"""; WorkingDir: "{app}\desktop_ui"; IconFilename: "{app}\desktop_ui\web\assets\brand\onoai.ico"
Name: "{autoprograms}\Cek komponen OnoAI"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\installer\setup.ps1"""

Name: "{autoprograms}\Perbarui OnoAI"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\installer\update.ps1"""

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\installer\setup.ps1"""; StatusMsg: "Memeriksa dan memasang komponen..."

[UninstallDelete]
Type: filesandordirs; Name: "{app}\backup"
Type: filesandordirs; Name: "{app}\installer"
Type: files; Name: "{app}\version.txt"
Type: files; Name: "{app}\failed.txt"
Type: filesandordirs; Name: "{app}\agent"
Type: filesandordirs; Name: "{app}\desktop_ui"
Type: filesandordirs; Name: "{app}\python"
Type: files; Name: "{app}\installed.flag"
