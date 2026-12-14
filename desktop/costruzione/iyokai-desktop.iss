; Installatore di iYokai Desktop (Inno Setup 6): PER MACCHINA, in Programmi, con il permesso di amministratore (D198). La cartella la scrivono solo
; gli amministratori: in modalità torneo il programma si rilancia da amministratore (D197) e non può partire da una cartella che ogni programma
; dell'utente può cambiare. Chi ha la vecchia installazione per utente (%LOCALAPPDATA%\Programs\iYokai Desktop) la vede sostituita: la vecchia cartella
; e la sua voce di disinstallazione si tolgono, le impostazioni (%APPDATA%\iYokai) restano. Gli aggiornamenti automatici chiedono il permesso di Windows.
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
PrivilegesRequired=admin
DefaultDirName={autopf}\iYokai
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
Name: "{autoprograms}\{#NomeApp}"; Filename: "{app}\iYokai.exe"; Parameters: "gui"; AppUserModelID: "iYokai.Desktop"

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
const
  CHIAVE_RUN = 'Software\Microsoft\Windows\CurrentVersion\Run';
  CHIAVE_DISINSTALLA_VECCHIA = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F1B7C52-3A4D-4E8B-9D21-5C0A7E94B3F1}_is1';

var
  AvvioPrima: Boolean;

function AvvioConWindowsAcceso: Boolean;
begin
  // «Avvia con Windows» acceso prima (anche con il nome vecchio): il disinstallatore della vecchia installazione toglie la voce, qui si ricorda.
  Result := AvvioPrima or RegValueExists(HKEY_CURRENT_USER, CHIAVE_RUN, 'iYokaiDesktop');
end;

procedure TogliVecchiaInstallazionePerUtente;
var
  Vecchia, Disinstalla: String;
  Codice: Integer;
begin
  // D198: la vecchia installazione per utente. Si toglie la cartella del programma e la sua voce di disinstallazione; le impostazioni stanno in %APPDATA%\iYokai e restano.
  Vecchia := ExpandConstant('{localappdata}\Programs\iYokai Desktop');
  AvvioPrima := RegValueExists(HKEY_CURRENT_USER, CHIAVE_RUN, 'iYokaiDesktop');
  if not DirExists(Vecchia) then
    Exit;
  Disinstalla := Vecchia + '\unins000.exe';
  if FileExists(Disinstalla) then
    Exec(Disinstalla, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, Codice);
  if DirExists(Vecchia) then
    DelTree(Vecchia, True, True, True);
  RegDeleteKeyIncludingSubkeys(HKEY_CURRENT_USER, CHIAVE_DISINSTALLA_VECCHIA);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
    TogliVecchiaInstallazionePerUtente;
end;
