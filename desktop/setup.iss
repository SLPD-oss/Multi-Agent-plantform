; 单用户安装。程序文件与实验数据分开存放，卸载时保留用户数据库。
[Setup]
AppId=org.slpd.agentlab
AppName=Agent Lab
AppVersion={#LabVersion}
AppPublisher=SLPD-oss
DefaultDirName={localappdata}\Programs\Agent Lab
DefaultGroupName=Agent Lab
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
DisableProgramGroupPage=yes
DisableWelcomePage=no
OutputDir=..\build
OutputBaseFilename=AgentLab-Setup-x64
SetupIconFile=..\build\lab.ico
UninstallDisplayIcon={app}\Agent Lab.exe
Compression=lzma2/fast
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Files]
Source: "..\dist\Agent Lab\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Icons]
Name: "{autoprograms}\Agent Lab"; Filename: "{app}\Agent Lab.exe"
Name: "{autodesktop}\Agent Lab"; Filename: "{app}\Agent Lab.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Agent Lab.exe"; Description: "Launch Agent Lab"; Flags: nowait postinstall skipifsilent
