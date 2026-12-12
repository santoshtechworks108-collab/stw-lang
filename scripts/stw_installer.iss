#define AppName "STW Lang"
#define AppVersion "2.1.0"
#ifndef AppExe
  #define AppExe "..\dist\stw.exe"
#endif

[Setup]
AppId={{FF8D92EF-61C0-4A2D-A6B8-B25F3E547B6F}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Santosh TechWorks
DefaultDirName={autopf}\STW Lang
DefaultGroupName=STW Lang
OutputDir=..\dist\installer
OutputBaseFilename=stw-setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
SetupIconFile=..\stw_lang\assets\stw.ico
UninstallDisplayIcon={app}\stw.exe
ChangesAssociations=yes

[Files]
Source: "{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\STW Lang"; Filename: "{app}\stw.exe"

[Registry]
; File association for .stw files
Root: HKA; Subkey: "Software\Classes\.stw"; ValueType: string; ValueName: ""; ValueData: "STWLangFile"; Flags: uninsdeletevalue uninsdeletekeyifempty
Root: HKA; Subkey: "Software\Classes\STWLangFile"; ValueType: string; ValueName: ""; ValueData: "STW Script File"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\STWLangFile\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\stw.exe,0"
Root: HKA; Subkey: "Software\Classes\STWLangFile\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\stw.exe"" ""%1"""

[Run]
Filename: "{app}\stw.exe"; Description: "Launch STW Lang"; Flags: postinstall nowait skipifsilent
