//! ac_driver/rust/servizio/src/win/sistema.rs
//! ==========================================
//! Ora, orologio, tabelle del firmware, riavvio con avviso e uscita a riga di comando.
//! Funzioni coperte: D188, D197, D205
use super::{Handle, errore};
use alloc::vec::Vec;
use core::ptr::{null, null_mut};
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::Security::*;
use windows_sys::Win32::Storage::FileSystem::WriteFile;
use windows_sys::Win32::System::Console::{GetStdHandle, STD_HANDLE};
use windows_sys::Win32::System::RemoteDesktop::WTSGetActiveConsoleSessionId;
use windows_sys::Win32::System::Shutdown::*;
use windows_sys::Win32::System::SystemInformation::*;
use windows_sys::Win32::System::Threading::{GetCurrentProcess, OpenProcessToken};
use windows_sys::Win32::System::Time::{FileTimeToSystemTime, SystemTimeToFileTime};

pub use windows_sys::Win32::System::Console::{STD_ERROR_HANDLE, STD_OUTPUT_HANDLE};

pub fn ft(t: &FILETIME) -> u64 {
    u64::from(t.dwHighDateTime) << 32 | u64::from(t.dwLowDateTime)
}
fn da_ft(v: u64) -> FILETIME {
    FILETIME { dwLowDateTime: v as u32, dwHighDateTime: (v >> 32) as u32 }
}
/// Centinaia di nanosecondi dal 1601 (FILETIME, UTC).
pub fn adesso() -> u64 {
    let mut t = FILETIME::default();
    // SAFETY: uscita valida.
    unsafe { GetSystemTimeAsFileTime(&mut t) };
    ft(&t)
}
pub fn ora_unix() -> u64 {
    adesso().saturating_sub(116_444_736_000_000_000) / 10_000_000
}
/// Millisecondi dall'accensione.
pub fn tick() -> u64 {
    // SAFETY: nessun argomento.
    unsafe { GetTickCount64() }
}
/// Anno, mese, giorno, ore, minuti, secondi (UTC) di un FILETIME.
pub fn data(v: u64) -> Option<[u16; 6]> {
    let mut s = SYSTEMTIME::default();
    // SAFETY: ingresso e uscita validi.
    (unsafe { FileTimeToSystemTime(&da_ft(v), &mut s) } != 0)
        .then_some([s.wYear, s.wMonth, s.wDay, s.wHour, s.wMinute, s.wSecond])
}
/// Da UTC all'ora locale di oggi (come `setupapi.dev.log`) e ritorno.
pub fn locale(v: u64) -> Option<u64> {
    let mut l = FILETIME::default();
    // SAFETY: ingresso e uscita validi.
    (unsafe { windows_sys::Win32::Storage::FileSystem::FileTimeToLocalFileTime(&da_ft(v), &mut l) } != 0).then(|| ft(&l))
}
pub fn da_locale(d: [u16; 6]) -> Option<u64> {
    let [anno, mese, giorno, ore, minuti, secondi] = d;
    let s = SYSTEMTIME {
        wYear: anno,
        wMonth: mese,
        wDayOfWeek: 0,
        wDay: giorno,
        wHour: ore,
        wMinute: minuti,
        wSecond: secondi,
        wMilliseconds: 0,
    };
    let (mut l, mut u) = (FILETIME::default(), FILETIME::default());
    // SAFETY: ingressi e uscite validi.
    unsafe {
        let ok = SystemTimeToFileTime(&s, &mut l) != 0
            && windows_sys::Win32::Storage::FileSystem::LocalFileTimeToFileTime(&l, &mut u) != 0;
        ok.then(|| ft(&u))
    }
}

/// Una tabella del firmware vista da Windows.
pub(in crate::win) fn tabella_firmware(fornitore: [u8; 4], quale: u32) -> Option<Vec<u8>> {
    let f = u32::from_be_bytes(fornitore);
    // SAFETY: prima si chiede quanto serve, poi si dà un blocco di quella grandezza.
    unsafe {
        let n = GetSystemFirmwareTable(f, quale, null_mut(), 0);
        if n == 0 || n > 8 << 20 {
            return None;
        }
        let mut b = alloc::vec![0; n as usize];
        (GetSystemFirmwareTable(f, quale, b.as_mut_ptr(), n) == n).then_some(b)
    }
}
/// La tabella SMBIOS, con la sua testa di 8 byte.
pub fn smbios() -> Option<Vec<u8>> {
    tabella_firmware(*b"RSMB", 0)
}

/// La firma del processore (CPUID 1, EAX).
pub fn firma_cpu() -> u32 {
    core::arch::x86_64::__cpuid(1).eax
}

/// La sessione di Windows di chi siede davanti al PC.
pub fn sessione_console() -> Option<u32> {
    // SAFETY: nessun argomento.
    Some(unsafe { WTSGetActiveConsoleSessionId() }).filter(|&s| s != u32::MAX)
}

fn cambia_privilegio(nome: *const u16, stato: u32) -> Option<bool> {
    // SAFETY: strutture valide; l'handle del processo non si chiude, quello del token sì.
    unsafe {
        let mut t = null_mut();
        if OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &mut t) == 0 {
            return None;
        }
        let t = Handle::da(t)?;
        let mut p = TOKEN_PRIVILEGES {
            PrivilegeCount: 1,
            Privileges: [LUID_AND_ATTRIBUTES { Luid: LUID::default(), Attributes: stato }],
        };
        let (mut prima, mut n) = (TOKEN_PRIVILEGES::default(), 0);
        let fatto = LookupPrivilegeValueW(null(), nome, &mut p.Privileges[0].Luid) != 0
            && AdjustTokenPrivileges(t.h(), 0, &p, size_of_val(&prima) as u32, &mut prima, &mut n) != 0
            && errore() == ERROR_SUCCESS;
        fatto.then_some(prima.PrivilegeCount != 0)
    }
}
/// Un privilegio che il processo ha già ma spento (il servizio è SYSTEM), acceso finché serve.
pub(in crate::win) struct Privilegio(*const u16, bool);
impl Privilegio {
    pub(in crate::win) fn accendi(nome: *const u16) -> Option<Self> {
        cambia_privilegio(nome, SE_PRIVILEGE_ENABLED).map(|cambiato| Self(nome, cambiato))
    }
}
impl Drop for Privilegio {
    fn drop(&mut self) {
        if self.1 {
            cambia_privilegio(self.0, 0);
        }
    }
}
/// Riavvio con conto alla rovescia. `forzato`: i programmi aperti si chiudono senza poter chiedere di salvare.
pub fn riavvia(messaggio: &[u16], secondi: u32, forzato: bool) -> Result<(), u32> {
    let Some(_acceso) = Privilegio::accendi(SE_SHUTDOWN_NAME) else { return Err(errore()) };
    let motivo = SHTDN_REASON_MAJOR_APPLICATION | SHTDN_REASON_MINOR_INSTALLATION | SHTDN_REASON_FLAG_PLANNED;
    // SAFETY: testo chiuso da zero, questo computer.
    match unsafe { InitiateSystemShutdownExW(null(), super::z(messaggio), secondi, forzato.into(), 1, motivo) } {
        0 => Err(errore()),
        _ => Ok(()),
    }
}
pub fn annulla_riavvio() {
    // SAFETY: questo computer.
    unsafe { AbortSystemShutdownW(null()) };
}

/// Scrive su uscita o errori (solo con `prova`).
pub fn stampa(dove: STD_HANDLE, testo: &[u8]) {
    let mut n = 0;
    // SAFETY: un handle non valido fa solo fallire la scrittura.
    unsafe { WriteFile(GetStdHandle(dove), testo.as_ptr(), testo.len() as u32, &mut n, null_mut()) };
}
