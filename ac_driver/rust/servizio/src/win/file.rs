//! ac_driver/rust/servizio/src/win/file.rs
//! =======================================
//! File e cartelle in sola lettura. Le cancellazioni della pulizia stanno in `cancella.rs`.
//! Funzioni coperte: D172, D205
use super::cripto::{Impronta, Sha256};
use super::{Handle, errore, unisci, z};
use alloc::vec::Vec;
use core::ptr::{null, null_mut};
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::Storage::FileSystem::*;
use windows_sys::Win32::System::Environment::GetEnvironmentVariableW;
use windows_sys::Win32::System::LibraryLoader::GetModuleFileNameW;
use windows_sys::Win32::System::SystemInformation::{GetSystemDirectoryW, GetWindowsDirectoryW};

const TUTTI: u32 = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;
/// Oltre 256 MB un file non si legge.
const IMPRONTA_MAX: u64 = 256 << 20;

/// Chiede a Windows un percorso; ciò che non sta in MAX_PATH non vale.
fn percorso(f: impl FnOnce(*mut u16, u32) -> u32) -> Option<Vec<u16>> {
    let mut b = [0; MAX_PATH as usize];
    let n = f(b.as_mut_ptr(), MAX_PATH);
    (n != 0 && n < MAX_PATH).then(|| unisci(&[&b[..n as usize]]))
}
pub fn cartella_system32() -> Option<Vec<u16>> {
    // SAFETY: blocco e grandezza giusti (li dà `percorso`).
    percorso(|p, n| unsafe { GetSystemDirectoryW(p, n) })
}
pub fn cartella_windows() -> Option<Vec<u16>> {
    // SAFETY: come sopra.
    percorso(|p, n| unsafe { GetWindowsDirectoryW(p, n) })
}
pub fn questo_exe() -> Option<Vec<u16>> {
    // SAFETY: come sopra.
    percorso(|p, n| unsafe { GetModuleFileNameW(null_mut(), p, n) })
}
pub fn driver_installato() -> Option<Vec<u16>> {
    cartella_system32().map(|c| unisci(&[&c, larga!(r"\drivers\iyac.sys")]))
}
pub fn variabile(nome: &[u16]) -> Option<Vec<u16>> {
    // SAFETY: come sopra, nome chiuso da zero.
    percorso(|p, n| unsafe { GetEnvironmentVariableW(z(nome), p, n) })
}
/// L'unità di Windows, di solito `C:`.
pub fn unita_sistema() -> Option<Vec<u16>> {
    variabile(larga!("SystemDrive")).filter(|v| v.len() == 3 && v[1] == u16::from(b':'))
}

pub fn attributi(p: &[u16]) -> Option<u32> {
    // SAFETY: testo chiuso da zero.
    Some(unsafe { GetFileAttributesW(z(p)) }).filter(|&a| a != INVALID_FILE_ATTRIBUTES)
}
/// Il file non c'è (e non solo «non si legge»).
pub fn manca(p: &[u16]) -> bool {
    attributi(p).is_none() && matches!(errore(), ERROR_FILE_NOT_FOUND | ERROR_PATH_NOT_FOUND)
}
/// Quando è nato (FILETIME).
pub fn creato(p: &[u16]) -> Option<u64> {
    let mut a = WIN32_FILE_ATTRIBUTE_DATA::default();
    // SAFETY: uscita della grandezza giusta per la classe chiesta.
    (unsafe { GetFileAttributesExW(z(p), GetFileExInfoStandard, (&raw mut a).cast()) } != 0)
        .then(|| super::sistema::ft(&a.ftCreationTime))
}

pub struct File(pub(in crate::win) Handle);
impl File {
    pub(in crate::win) fn con(p: &[u16], accesso: u32, condiviso: u32, opzioni: u32) -> Option<Self> {
        // SAFETY: testo chiuso da zero.
        Handle::da(unsafe { CreateFileW(z(p), accesso, condiviso, null(), OPEN_EXISTING, opzioni, null_mut()) }).map(Self)
    }
    pub fn leggi(p: &[u16]) -> Option<Self> {
        Self::con(p, GENERIC_READ, TUTTI, FILE_FLAG_SEQUENTIAL_SCAN)
    }
    /// Aperto senza alcun diritto sui dati: basta per chiedere che cos'è.
    pub fn domande(p: &[u16]) -> Option<Self> {
        Self::con(p, 0, FILE_SHARE_READ | FILE_SHARE_WRITE, 0)
    }
    /// Un hub USB: per chiedere i descrittori serve la scrittura.
    pub fn hub(p: &[u16]) -> Option<Self> {
        Self::con(p, GENERIC_WRITE, FILE_SHARE_WRITE, 0)
    }
    pub fn byte(&self) -> Option<u64> {
        let mut n = 0;
        // SAFETY: uscita valida.
        if unsafe { GetFileSizeEx(self.0.h(), &mut n) } == 0 { None } else { u64::try_from(n).ok() }
    }
    pub fn vai(&self, dove: u64) -> bool {
        // SAFETY: nessuna uscita chiesta.
        unsafe { SetFilePointerEx(self.0.h(), dove as i64, null_mut(), FILE_BEGIN) != 0 }
    }
    /// Byte letti, 0 alla fine del file.
    pub fn prendi(&self, o: &mut [u8]) -> Option<usize> {
        let mut n = 0;
        // SAFETY: lunghezza dalla fetta.
        (unsafe { ReadFile(self.0.h(), o.as_mut_ptr(), o.len() as u32, &mut n, null_mut()) } != 0).then_some(n as usize)
    }
    pub fn sha256(&self) -> Option<Sha256> {
        let mut h = Impronta::nuova()?;
        let mut b = alloc::vec![0; 1 << 20];
        let mut totale = 0;
        loop {
            match self.prendi(&mut b)? {
                0 => return h.fine(),
                n => {
                    totale += n as u64;
                    if totale > IMPRONTA_MAX || !h.aggiungi(&b[..n]) {
                        return None;
                    }
                }
            }
        }
    }
}
pub fn sha256(p: &[u16]) -> Option<Sha256> {
    File::leggi(p)?.sha256()
}
/// Tutto il file, se sta nel tetto.
#[cfg(feature = "finto")]
pub fn intero(p: &[u16], tetto: u64) -> Option<Vec<u8>> {
    let f = File::leggi(p)?;
    let n = f.byte().filter(|&n| n <= tetto)?;
    let mut b = alloc::vec![0; n as usize];
    (f.prendi(&mut b)? == b.len()).then_some(b)
}

/// Una voce di una cartella.
pub struct Voce {
    pub nome: Vec<u16>,
    pub attributi: u32,
    pub byte: u64,
    pub creata: u64,
}
impl Voce {
    pub fn cartella(&self) -> bool {
        self.attributi & FILE_ATTRIBUTE_DIRECTORY != 0
    }
    /// Giunzione o link: non si segue mai.
    pub fn rimando(&self) -> bool {
        self.attributi & FILE_ATTRIBUTE_REPARSE_POINT != 0
    }
}
pub const RIMANDO: u32 = FILE_ATTRIBUTE_REPARSE_POINT;

pub struct Cartella {
    h: HANDLE,
    d: WIN32_FIND_DATAW,
    pronta: bool,
}
impl Drop for Cartella {
    fn drop(&mut self) {
        // SAFETY: è nostra e si chiude una volta sola.
        unsafe { FindClose(self.h) };
    }
}
/// Le voci di `cartella` (senza «.» e «..»).
pub fn elenca(cartella: &[u16]) -> Option<Cartella> {
    let barra = super::fino_a_zero(cartella).last() == Some(&u16::from(b'\\'));
    let cerca = unisci(&[cartella, if barra { larga!("*") } else { larga!(r"\*") }]);
    let mut d = WIN32_FIND_DATAW::default();
    // SAFETY: testo chiuso da zero, uscita della grandezza giusta.
    let h = unsafe {
        let (basta, grandi) = (FindExInfoBasic, FIND_FIRST_EX_LARGE_FETCH);
        FindFirstFileExW(z(&cerca), basta, (&raw mut d).cast(), FindExSearchNameMatch, null(), grandi)
    };
    (h != INVALID_HANDLE_VALUE).then(|| Cartella { h, d, pronta: true })
}
impl Iterator for Cartella {
    type Item = Voce;
    fn next(&mut self) -> Option<Voce> {
        loop {
            // SAFETY: handle valido, uscita della grandezza giusta.
            if !core::mem::take(&mut self.pronta) && unsafe { FindNextFileW(self.h, &mut self.d) } == 0 {
                return None;
            }
            let nome = super::fino_a_zero(&self.d.cFileName);
            if nome == [0x2E] || nome == [0x2E, 0x2E] {
                continue;
            }
            return Some(Voce {
                nome: nome.to_vec(),
                attributi: self.d.dwFileAttributes,
                byte: u64::from(self.d.nFileSizeHigh) << 32 | u64::from(self.d.nFileSizeLow),
                creata: super::sistema::ft(&self.d.ftCreationTime),
            });
        }
    }
}
