; Instalador de FRIDAY (Inno Setup 6). Se compila desde el workflow de GitHub:
;   iscc /DAppVersion=0.1.0 installer\friday.iss
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{F69B91E2-0357-4ADB-9D0A-E3A27392B55C}
AppName=FRIDAY
AppVersion={#AppVersion}
AppPublisher=FRIDAY
DefaultDirName={autopf}\FRIDAY
DefaultGroupName=FRIDAY
; Instala solo para el usuario actual: no pide permisos de administrador.
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=FRIDAY-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\FRIDAY.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; Flags: unchecked

[Files]
Source: "..\dist\FRIDAY\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\FRIDAY"; Filename: "{app}\FRIDAY.exe"
Name: "{autodesktop}\FRIDAY"; Filename: "{app}\FRIDAY.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\FRIDAY.exe"; Description: "Abrir FRIDAY"; Flags: nowait postinstall skipifsilent
