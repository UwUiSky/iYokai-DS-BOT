//! desktop/rust/windows/src/cartelle.rs
//! ====================================
//! Cartelle di Windows, permessi e file del programma elevato. I percorsi li dice Windows, mai le variabili d'ambiente; file e cartelle
//! si aprono senza seguire i collegamenti, e attributi, permessi e contenuto vengono dalla stessa maniglia.
//! Funzioni coperte: D197, D198, D199, D200, #189

use std::ffi::OsString;
use std::fs::{File, OpenOptions};
use std::io::{self, Read};
use std::os::windows::ffi::OsStringExt;
use std::os::windows::fs::{MetadataExt, OpenOptionsExt};
use std::os::windows::io::{AsRawHandle, OwnedHandle};
use std::path::{Path, PathBuf};
use std::ptr::null_mut;
use std::slice;

use windows_sys::Win32::Foundation::{HANDLE, LocalFree};
use windows_sys::Win32::Security::Authorization::{
    ConvertSecurityDescriptorToStringSecurityDescriptorW, ConvertSidToStringSidW,
    ConvertStringSecurityDescriptorToSecurityDescriptorW, GetSecurityInfo, SDDL_REVISION_1, SE_FILE_OBJECT,
};
use windows_sys::Win32::Security::{
    DACL_SECURITY_INFORMATION, GetTokenInformation, OWNER_SECURITY_INFORMATION, SECURITY_ATTRIBUTES, TOKEN_QUERY, TOKEN_USER,
    TokenUser,
};
use windows_sys::Win32::Storage::FileSystem::{
    CreateDirectoryW, FILE_ATTRIBUTE_DIRECTORY, FILE_ATTRIBUTE_REPARSE_POINT, FILE_FLAG_BACKUP_SEMANTICS,
    FILE_FLAG_OPEN_REPARSE_POINT, FILE_READ_ATTRIBUTES, FILE_SHARE_DELETE, FILE_SHARE_READ, FILE_SHARE_WRITE, READ_CONTROL,
};
use windows_sys::Win32::System::RemoteDesktop::{WTSGetActiveConsoleSessionId, WTSQueryUserToken};
use windows_sys::Win32::System::SystemInformation::GetSystemDirectoryW;
use windows_sys::Win32::System::Threading::{GetCurrentProcess, OpenProcessToken};
use windows_sys::Win32::UI::Shell::{CSIDL_COMMON_APPDATA, CSIDL_PROGRAM_FILES, CSIDL_PROGRAM_FILESX86, SHGetFolderPathW};

use crate::{largo, riuscito, tieni};

const PERCORSO_MAX: usize = 520;
const TOKEN_MAX: u32 = 1024;
const INFORMAZIONI: u32 = OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION;

fn percorso(b: &[u16]) -> io::Result<PathBuf> {
    let n = b.iter().position(|&c| c == 0).filter(|&n| n > 0).ok_or(io::ErrorKind::NotFound)?;
    Ok(OsString::from_wide(&b[..n]).into())
}

fn cartella(quale: u32) -> io::Result<PathBuf> {
    let mut b = [0; PERCORSO_MAX];
    if unsafe { SHGetFolderPathW(null_mut(), quale as i32, null_mut(), 0, b.as_mut_ptr()) } != 0 {
        return Err(io::ErrorKind::NotFound.into());
    }
    percorso(&b)
}

pub fn programdata() -> io::Result<PathBuf> {
    cartella(CSIDL_COMMON_APPDATA)
}

/// Programmi a 64 e a 32 bit.
pub fn programmi() -> Vec<PathBuf> {
    [CSIDL_PROGRAM_FILES, CSIDL_PROGRAM_FILESX86].into_iter().filter_map(|c| cartella(c).ok()).collect()
}

pub fn system32() -> io::Result<PathBuf> {
    let mut b = [0; PERCORSO_MAX];
    if unsafe { GetSystemDirectoryW(b.as_mut_ptr(), PERCORSO_MAX as u32) } == 0 {
        return Err(io::Error::last_os_error());
    }
    percorso(&b)
}

/// La memoria che Windows dà con `LocalAlloc`.
struct Locale<T>(*mut T);

impl<T> Drop for Locale<T> {
    fn drop(&mut self) {
        unsafe { LocalFree(self.0.cast()) };
    }
}

impl Locale<u16> {
    fn testo(&self) -> String {
        let n = (0..).take_while(|&i| unsafe { *self.0.add(i) } != 0).count();
        String::from_utf16_lossy(unsafe { slice::from_raw_parts(self.0, n) })
    }
}

fn sid_del_token(token: &OwnedHandle) -> io::Result<String> {
    let (token, mut n) = (token.as_raw_handle(), 0);
    unsafe { GetTokenInformation(token, TokenUser, null_mut(), 0, &mut n) }; // la prima chiamata dice solo quanto serve
    if !(size_of::<TOKEN_USER>() as u32..=TOKEN_MAX).contains(&n) {
        return Err(io::ErrorKind::InvalidData.into());
    }
    let mut b = [0u64; TOKEN_MAX as usize / 8]; // allineato per `TOKEN_USER`
    riuscito(unsafe { GetTokenInformation(token, TokenUser, b.as_mut_ptr().cast(), n, &mut n) })?;
    let (utente, mut sid) = (unsafe { &*b.as_ptr().cast::<TOKEN_USER>() }, null_mut());
    riuscito(unsafe { ConvertSidToStringSidW(utente.User.Sid, &mut sid) })?;
    Ok(Locale(sid).testo())
}

/// Il SID dell'utente del processo, dal suo token.
pub fn sid_processo() -> io::Result<String> {
    let mut token: HANDLE = null_mut();
    riuscito(unsafe { OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &mut token) })?;
    sid_del_token(&unsafe { tieni(token) }?)
}

/// Chi siede al PC: l'utente della console (serve il privilegio di SYSTEM), altrimenti quello del processo.
pub fn sid_interattivo() -> io::Result<String> {
    let (sessione, mut token) = (unsafe { WTSGetActiveConsoleSessionId() }, null_mut());
    if sessione != u32::MAX && unsafe { WTSQueryUserToken(sessione, &mut token) } != 0 {
        return sid_del_token(&unsafe { tieni(token) }?);
    }
    sid_processo()
}

/// La cartella nasce già con i suoi permessi: in nessun momento è aperta a tutti. Errore se c'è già.
pub fn crea(cartella: &Path, sddl: &str) -> io::Result<()> {
    let mut sd = null_mut();
    riuscito(unsafe {
        ConvertStringSecurityDescriptorToSecurityDescriptorW(largo(sddl).as_ptr(), SDDL_REVISION_1, &mut sd, null_mut())
    })?;
    let sd = Locale(sd);
    let permessi =
        SECURITY_ATTRIBUTES { nLength: size_of::<SECURITY_ATTRIBUTES>() as u32, lpSecurityDescriptor: sd.0, bInheritHandle: 0 };
    riuscito(unsafe { CreateDirectoryW(largo(cartella).as_ptr(), &permessi) })
}

/// Proprietario e permessi. Un collegamento è un errore.
pub fn leggi_sddl(percorso: &Path) -> io::Result<String> {
    let f = OpenOptions::new()
        .access_mode(READ_CONTROL | FILE_READ_ATTRIBUTES)
        .share_mode(FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE)
        .custom_flags(FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT)
        .open(percorso)?;
    if f.metadata()?.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
        return Err(io::ErrorKind::InvalidInput.into());
    }
    let (maniglia, mut sd, mut sddl) = (f.as_raw_handle(), null_mut(), null_mut());
    let (n, no) = (null_mut(), null_mut());
    let codice = unsafe { GetSecurityInfo(maniglia, SE_FILE_OBJECT, INFORMAZIONI, n, n, no, no, &mut sd) };
    if codice != 0 {
        return Err(io::Error::from_raw_os_error(codice as i32));
    }
    let sd = Locale(sd);
    riuscito(unsafe {
        ConvertSecurityDescriptorToStringSecurityDescriptorW(sd.0, SDDL_REVISION_1, INFORMAZIONI, &mut sddl, null_mut())
    })?;
    Ok(Locale(sddl).testo())
}

/// Un file vero aperto in lettura: né collegamento né cartella. Finché resta aperto nessuno ci scrive.
fn apri(percorso: &Path, condivisione: u32) -> io::Result<File> {
    let f = OpenOptions::new().read(true).share_mode(condivisione).custom_flags(FILE_FLAG_OPEN_REPARSE_POINT).open(percorso)?;
    if f.metadata()?.file_attributes() & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY) != 0 {
        return Err(io::ErrorKind::InvalidInput.into());
    }
    Ok(f)
}

pub fn apri_file(percorso: &Path) -> io::Result<File> {
    apri(percorso, FILE_SHARE_READ | FILE_SHARE_DELETE)
}

/// Come `apri_file`, ma nessuno può neanche cancellarlo o sostituirlo finché resta aperto.
pub fn apri_bloccato(percorso: &Path) -> io::Result<File> {
    apri(percorso, FILE_SHARE_READ)
}

pub fn leggi_file(percorso: &Path, tetto: u64) -> io::Result<Vec<u8>> {
    let f = apri_file(percorso)?;
    let n = f.metadata()?.len();
    if n > tetto {
        return Err(io::ErrorKind::FileTooLarge.into());
    }
    let mut b = Vec::new();
    f.take(n).read_to_end(&mut b)?;
    Ok(b)
}
