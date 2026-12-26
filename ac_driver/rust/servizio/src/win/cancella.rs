//! ac_driver/rust/servizio/src/win/cancella.rs
//! ===========================================
//! Cancellare un file con lo stesso handle con cui lo si è controllato: il servizio è SYSTEM, quindi mai una corsa con una
//! giunzione messa dopo il controllo.
//! Funzioni coperte: D197
use super::file::File;
use super::{errore, fino_a_zero, inizia, uguali, z};
use alloc::vec::Vec;
use core::ptr::null;
use windows_sys::Win32::Foundation::{ERROR_ACCESS_DENIED, GENERIC_READ};
use windows_sys::Win32::Storage::FileSystem::*;
use windows_sys::Win32::System::WindowsProgramming::DRIVE_FIXED;

pub use windows_sys::Win32::Foundation::{ERROR_FILE_NOT_FOUND, ERROR_PATH_NOT_FOUND, ERROR_SHARING_VIOLATION};

const TUTTI: u32 = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;
const LUNGO: &[u16] = larga!(r"\\?\");

/// Il percorso senza `\\?\`.
pub fn semplice(p: &[u16]) -> &[u16] {
    let p = fino_a_zero(p);
    if inizia(p, LUNGO) { &p[LUNGO.len() - 1..] } else { p }
}

impl File {
    /// Apre un file vero (non una cartella, un link o una giunzione) che stia davvero in quel percorso; se no l'errore.
    pub fn preso(p: &[u16], per_cancellare: bool) -> Result<Self, u32> {
        let (accesso, condiviso) = if per_cancellare { (GENERIC_READ | DELETE, FILE_SHARE_READ) } else { (GENERIC_READ, TUTTI) };
        let f = Self::con(p, accesso, condiviso, FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_SEQUENTIAL_SCAN).ok_or_else(errore)?;
        if f.semplice() && f.sta_in(p) { Ok(f) } else { Err(ERROR_ACCESS_DENIED) }
    }
    fn semplice(&self) -> bool {
        let mut t = FILE_ATTRIBUTE_TAG_INFO::default();
        let n = size_of_val(&t) as u32;
        // SAFETY: uscita della grandezza giusta per la classe chiesta.
        let ok = unsafe { GetFileInformationByHandleEx(self.0.h(), FileAttributeTagInfo, (&raw mut t).cast(), n) != 0 };
        ok && t.FileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY) == 0
    }
    /// Il percorso finale è quello visitato: una cartella cambiata in giunzione dopo la visita porterebbe altrove.
    fn sta_in(&self, p: &[u16]) -> bool {
        let mut b = [0u16; 1100];
        // SAFETY: grandezza vera del blocco.
        let n = unsafe {
            GetFinalPathNameByHandleW(self.0.h(), b.as_mut_ptr(), b.len() as u32, FILE_NAME_NORMALIZED | VOLUME_NAME_DOS)
        };
        let Some(finale) = b.get(..n as usize).filter(|f| !f.is_empty()) else { return false };
        !inizia(finale, larga!(r"\\?\UNC\")) && uguali(semplice(finale), semplice(p)) // mai condivisioni di rete
    }
    /// Cancella questo file, non il percorso: il nome sparisce subito anche se altri lo leggono.
    pub fn cancella(&self) -> bool {
        let modo = FILE_DISPOSITION_FLAG_DELETE
            | FILE_DISPOSITION_FLAG_POSIX_SEMANTICS
            | FILE_DISPOSITION_FLAG_IGNORE_READONLY_ATTRIBUTE;
        let nuova = FILE_DISPOSITION_INFO_EX { Flags: modo };
        let vecchia = FILE_DISPOSITION_INFO { DeleteFile: 1 };
        // SAFETY: strutture della grandezza giusta per la loro classe. La seconda è per i Windows più vecchi: alla chiusura.
        unsafe {
            let h = self.0.h();
            SetFileInformationByHandle(h, FileDispositionInfoEx, (&raw const nuova).cast(), size_of_val(&nuova) as u32) != 0
                || SetFileInformationByHandle(h, FileDispositionInfo, (&raw const vecchia).cast(), size_of_val(&vecchia) as u32)
                    != 0
        }
    }
}

/// Da togliere al prossimo riavvio: solo per i nostri file installati, in cartelle per soli amministratori.
pub fn al_riavvio(p: &[u16]) -> bool {
    // SAFETY: testo chiuso da zero; senza destinazione vuol dire cancellare.
    unsafe { MoveFileExW(z(p), null(), MOVEFILE_DELAY_UNTIL_REBOOT) != 0 }
}
/// Toglie una cartella vuota.
pub fn cartella(p: &[u16]) -> Result<(), u32> {
    // SAFETY: testo chiuso da zero.
    if unsafe { RemoveDirectoryW(z(p)) } == 0 { Err(errore()) } else { Ok(()) }
}
/// Le radici dei dischi fissi, come `C:\`.
pub fn dischi_fissi() -> Vec<Vec<u16>> {
    let mut b = [0u16; 256];
    // SAFETY: grandezza vera del blocco, che nasce a zero: l'ultimo testo resta chiuso.
    let n = unsafe { GetLogicalDriveStringsW(b.len() as u32 - 1, b.as_mut_ptr()) } as usize;
    let Some(b) = b.get(..n) else { return Vec::new() };
    let radici = b.split(|&c| c == 0).filter(|r| !r.is_empty()).map(|r| super::unisci(&[r]));
    // SAFETY: testo chiuso da zero.
    radici.filter(|r| unsafe { GetDriveTypeW(z(r)) } == DRIVE_FIXED).collect()
}
