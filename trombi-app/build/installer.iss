; Installateur du Trombinoscope (Inno Setup 6).
; À lancer APRÈS build_nuitka.py, depuis le dossier trombi-app :
;   & "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" build\installer.iss
; (ou "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" si Inno Setup est installé pour tous)
; Les chemins ci-dessous sont relatifs au dossier de ce script (build\).

#define MyAppName "Trombinoscope"
#define MyAppExeName "trombinoscope.exe"
#define DistDir "..\dist\main.dist"
; La version n'est écrite qu'à un endroit (pyproject.toml) : Nuitka l'a recopiée
; dans les propriétés de l'exe, on la relit ici. Windows la stocke sur 4 nombres
; (0.1.0.0) : on garde les 3 premiers pour obtenir x.y.z.
#define VerMajeur
#define VerMineur
#define VerCorrectif
#define VerBuild
#expr GetVersionComponents(DistDir + "\" + MyAppExeName, VerMajeur, VerMineur, VerCorrectif, VerBuild)
#define MyAppVersion Str(VerMajeur) + "." + Str(VerMineur) + "." + Str(VerCorrectif)

[Setup]
; Identifiant unique du logiciel : Windows s'en sert pour reconnaître une mise à
; jour et pour la désinstallation. Ne jamais le changer d'une version à l'autre.
; ({{ : une accolade doublée = une accolade littérale)
AppId={{C43A0F0B-B32A-4DDA-9B8E-55B6822AE29B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=LP EVRY
; {autopf} = Program Files (installation pour tous) ou
; %LOCALAPPDATA%\Programs (installation pour l'utilisateur seul).
DefaultDirName={autopf}\{#MyAppName}
DisableProgramGroupPage=yes
; Pas besoin d'être administrateur : par défaut on installe pour l'utilisateur
; courant ; la boîte de dialogue permet de choisir « pour tous » (droits admin).
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=trombinoscope_setup_{#MyAppVersion}
SetupIconFile=..\assets\icone.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
; Case à cocher « Créer une icône sur le Bureau », décochée par défaut.
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Tout le dossier produit par Nuitka (exe, DLL, assets\...).
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Raccourci dans le menu Démarrer, et sur le Bureau si la case est cochée.
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Case « Lancer Trombinoscope » sur la dernière page de l'installation.
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

; Pas de section [UninstallDelete] pour Documents\Trombinoscopes : la
; désinstallation supprime le programme, jamais les trombinoscopes de l'utilisateur.
