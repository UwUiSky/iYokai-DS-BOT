; Installatore di iYokai Desktop (Inno Setup 6): per utente, senza amministratore.
; Costruzione: costruzione\costruisci.ps1. Firma (facoltativa): iscc /DFirma, con lo strumento "firma" definito nell'ambiente.
#define NomeApp "iYokai Desktop"
#define Versione GetEnv("IYOKAI_VERSIONE")
#if Versione == ""
  #define Versione "0.1.0"
#endif

[Setup]
AppId={{6F1B7C52-3A4D-4E8B-9D21-5C0A7E94B3F1}
AppName={#NomeApp}
AppVersion={#Versione}
AppPublisher=iYokai
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\iYokai Desktop
DisableProgramGroupPage=yes
OutputDir=..\build\installatore
OutputBaseFilename=iYokaiDesktop-Setup-{#Versione}
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#NomeApp}
#ifdef Firma
SignTool=firma $f
SignedUninstaller=yes
#endif

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "ja"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "uk"; MessagesFile: "compiler:Languages\Ukrainian.isl"
; Coreano e cinese semplificato non sono nell'installazione ufficiale di Inno: l'installatore resta in inglese per loro.

[Files]
Source: "..\build\avvio_exe.dist\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
; L'AppUserModelID deve essere lo stesso di gui/windows.py (AUMID): serve ai toast con i bottoni.
Name: "{userprograms}\{#NomeApp}"; Filename: "{app}\iYokaiDesktop.exe"; Parameters: "gui"; AppUserModelID: "iYokai.Desktop"

[Registry]
; Se la persona aveva acceso «Avvia con Windows», alla disinstallazione la voce sparisce.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "iYokaiDesktop"; ValueType: none; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\iYokaiDesktop.exe"; Parameters: "gui"; Description: "{#NomeApp}"; Flags: nowait postinstall skipifsilent
