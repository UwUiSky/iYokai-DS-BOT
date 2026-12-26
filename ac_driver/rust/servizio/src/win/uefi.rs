//! ac_driver/rust/servizio/src/win/uefi.rs
//! =======================================
//! I nomi delle variabili UEFI e la tabella ACPI WSMT. Nessun valore letto, nessuna scrittura.
//! Funzioni coperte: D187
use super::sistema::{Privilegio, tabella_firmware};
use alloc::vec::Vec;
use windows_sys::Win32::Foundation::{NTSTATUS, STATUS_BUFFER_TOO_SMALL};
use windows_sys::Win32::Security::SE_SYSTEM_ENVIRONMENT_NAME;

#[link(name = "ntdll", kind = "raw-dylib")]
unsafe extern "system" {
    fn NtEnumerateSystemEnvironmentValuesEx(classe: u32, blocco: *mut u8, byte: *mut u32) -> NTSTATUS;
}

/// L'elenco grezzo: per ogni voce dove sta la successiva (0 = ultima), GUID e nome.
pub fn variabili() -> Option<Vec<u8>> {
    const NOMI: u32 = 1;
    const MASSIMO: u32 = 2 << 20;
    let _acceso = Privilegio::accendi(SE_SYSTEM_ENVIRONMENT_NAME)?; // il servizio è SYSTEM: ce l'ha ma spento
    let mut n: u32 = 64 * 1024;
    for _ in 0..4 {
        let mut b = alloc::vec![0; n as usize];
        let mut usati = n;
        // SAFETY: lunghezza vera del blocco.
        let st = unsafe { NtEnumerateSystemEnvironmentValuesEx(NOMI, b.as_mut_ptr(), &mut usati) };
        if st >= 0 {
            b.truncate(usati as usize);
            return Some(b);
        }
        if st != STATUS_BUFFER_TOO_SMALL || usati <= n || usati > MASSIMO {
            return None;
        }
        n = usati + 4096;
    }
    None
}
/// La tabella WSMT (l'ID di Windows è la firma al contrario).
pub fn wsmt() -> Option<Vec<u8>> {
    tabella_firmware(*b"ACPI", u32::from_le_bytes(*b"WSMT")).filter(|t| (40..=4096).contains(&t.len()))
}
