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
OutputBaseFilename=iYokai-Setup-{#Versione}
Compression=lzma2
SolidCompression=yes
; Licenza del programma (pagina da accettare) e licenze di terzi (ffmpeg GPL con il sorgente, PySide6 LGPL) (AG, D163).
LicenseFile=licenze\LICENZA-en.txt
InfoBeforeFile=licenze\LICENZE-TERZI.txt
; Aggiornamento automatico: il programma lancia questo installatore in silenzio e si chiude; Inno chiude ciò che resta aperto.
CloseApplications=yes
RestartApplications=no
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#NomeApp}
#ifdef Firma
SignTool=firma $f
SignedUninstaller=yes
#endif

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"; LicenseFile: "licenze\LICENZA-it.txt"
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "ja"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "uk"; MessagesFile: "compiler:Languages\Ukrainian.isl"
; Coreano e cinese semplificato non sono nell'installazione ufficiale di Inno: l'installatore resta in inglese per loro.

[InstallDelete]
; Un aggiornamento non lascia librerie della versione vecchia: il controllo dei file le vedrebbe come programmi in più.
Type: files; Name: "{app}\*.dll"
Type: files; Name: "{app}\*.pyd"
Type: files; Name: "{app}\ffmpeg\*.exe"
Type: files; Name: "{app}\ffmpeg\*.dll"
Type: files; Name: "{app}\integrita.*"
; Dalla versione con il torneo il programma si chiama iYokai.exe (D197): chi aggiorna dal nome vecchio lo perde qui, e le voci sotto
; (collegamento, avvio con Windows) puntano già al nome nuovo.
Type: files; Name: "{app}\iYokaiDesktop.exe"

[Files]
Source: "..\build\avvio_exe.dist\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
; L'AppUserModelID deve essere lo stesso di gui/windows.py (AUMID): serve ai toast con i bottoni.
Name: "{userprograms}\{#NomeApp}"; Filename: "{app}\iYokai.exe"; Parameters: "gui"; AppUserModelID: "iYokai.Desktop"

[Registry]
; Se la persona aveva acceso «Avvia con Windows», alla disinstallazione la voce sparisce.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "iYokaiDesktop"; ValueType: none; Flags: dontcreatekey uninsdeletevalue
; Chi aveva «Avvia con Windows» acceso con il nome vecchio lo ritrova acceso con quello nuovo (solo se la voce c'era).
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "iYokaiDesktop"; ValueType: string; ValueData: """{app}\iYokai.exe"" gui --nascosto"; Flags: uninsdeletevalue; Check: AvvioConWindowsAcceso

[Run]
Filename: "{app}\iYokai.exe"; Parameters: "gui"; Description: "{#NomeApp}"; Flags: nowait postinstall skipifsilent
; Dopo un aggiornamento in silenzio il programma riparte da solo, nella barra delle notifiche, con la persona di prima.
Filename: "{app}\iYokai.exe"; Parameters: "gui --nascosto"; Flags: nowait runasoriginaluser; Check: WizardSilent

[Code]
function AvvioConWindowsAcceso: Boolean;
begin
  Result := RegValueExists(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'iYokaiDesktop');
end;
