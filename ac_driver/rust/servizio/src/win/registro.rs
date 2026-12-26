//! ac_driver/rust/servizio/src/win/registro.rs
//! ===========================================
//! Registro di Windows, sempre sotto HKEY_LOCAL_MACHINE.
//! Funzioni coperte: D188, D197, D205
use super::z;
use alloc::vec::Vec;
use core::ptr::{null, null_mut};
use windows_sys::Win32::Foundation::{ERROR_FILE_NOT_FOUND, ERROR_SUCCESS, FILETIME};
use windows_sys::Win32::System::Registry::*;

pub struct Chiave(HKEY);
impl Drop for Chiave {
    fn drop(&mut self) {
        // SAFETY: è nostra e si chiude una volta sola.
        unsafe { RegCloseKey(self.0) };
    }
}

fn aperta(r: u32, k: HKEY) -> Option<Chiave> {
    (r == ERROR_SUCCESS && !k.is_null()).then(|| Chiave(k))
}
pub fn apri(sotto: &[u16]) -> Option<Chiave> {
    let mut k = null_mut();
    // SAFETY: testo chiuso da zero, uscita valida.
    aperta(unsafe { RegOpenKeyExW(HKEY_LOCAL_MACHINE, z(sotto), 0, KEY_READ, &mut k) }, k)
}
/// Aperta (o creata) solo per scrivere valori.
pub fn crea(sotto: &[u16]) -> Option<Chiave> {
    let mut k = null_mut();
    // SAFETY: come sopra.
    let r = unsafe { RegCreateKeyExW(HKEY_LOCAL_MACHINE, z(sotto), 0, null(), 0, KEY_SET_VALUE, null(), &mut k, null_mut()) };
    aperta(r, k)
}
/// Cancella la chiave e tutto quello che contiene. Vero anche se non c'era.
pub fn cancella(sotto: &[u16]) -> bool {
    // SAFETY: testo chiuso da zero.
    matches!(unsafe { RegDeleteTreeW(HKEY_LOCAL_MACHINE, z(sotto)) }, ERROR_SUCCESS | ERROR_FILE_NOT_FOUND)
}

fn valore(k: HKEY, sotto: *const u16, nome: &[u16], tipi: u32, out: &mut [u8]) -> Option<usize> {
    let mut n = out.len() as u32;
    // SAFETY: `n` è la grandezza vera di `out`; Windows controlla il tipo.
    let r = unsafe { RegGetValueW(k, sotto, z(nome), tipi, null_mut(), out.as_mut_ptr().cast(), &mut n) };
    (r == ERROR_SUCCESS).then_some((n as usize).min(out.len()))
}
fn numero(k: HKEY, sotto: *const u16, nome: &[u16], tipi: u32) -> Option<u32> {
    let mut b = [0; 4];
    valore(k, sotto, nome, RRF_RT_REG_DWORD | tipi, &mut b).filter(|&n| n == 4).map(|_| u32::from_le_bytes(b))
}
/// Testo fino allo zero, al massimo `N` byte zero compreso.
fn testo<const N: usize>(k: HKEY, sotto: *const u16, nome: &[u16], tipi: u32) -> Option<Vec<u16>> {
    let mut b = [0u8; N];
    let n = valore(k, sotto, nome, tipi, &mut b)?;
    Some(b[..n].chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).take_while(|&c| c != 0).collect())
}

/// Valori letti senza aprire la chiave. `A64`: sempre il registro a 64 bit.
pub const A64: u32 = RRF_SUBKEY_WOW6464KEY;
pub fn leggi_numero(sotto: &[u16], nome: &[u16], tipi: u32) -> Option<u32> {
    numero(HKEY_LOCAL_MACHINE, z(sotto), nome, tipi)
}
pub fn leggi_testo<const N: usize>(sotto: &[u16], nome: &[u16], tipi: u32) -> Option<Vec<u16>> {
    testo::<N>(HKEY_LOCAL_MACHINE, z(sotto), nome, RRF_RT_REG_SZ | tipi)
}
pub fn leggi_binario(sotto: &[u16], nome: &[u16], out: &mut [u8]) -> Option<usize> {
    valore(HKEY_LOCAL_MACHINE, z(sotto), nome, RRF_RT_REG_BINARY, out)
}

impl Chiave {
    pub(in crate::win) fn da(k: HKEY) -> Self {
        Self(k)
    }
    pub fn numero(&self, nome: &[u16]) -> Option<u32> {
        numero(self.0, null(), nome, 0)
    }
    pub fn testo<const N: usize>(&self, nome: &[u16]) -> Option<Vec<u16>> {
        testo::<N>(self.0, null(), nome, RRF_RT_REG_SZ)
    }
    pub fn binario(&self, nome: &[u16], out: &mut [u8]) -> Option<usize> {
        valore(self.0, null(), nome, RRF_RT_REG_BINARY, out)
    }
    pub fn sotto(&self, nome: &[u16]) -> Option<Self> {
        let mut k = null_mut();
        // SAFETY: chiave aperta, testo chiuso da zero.
        aperta(unsafe { RegOpenKeyExW(self.0, z(nome), 0, KEY_READ, &mut k) }, k)
    }
    /// Un valore di testo di una sottochiave, con le variabili d'ambiente lasciate come sono.
    pub fn testo_di<const N: usize>(&self, sotto: &[u16], nome: &[u16]) -> Option<Vec<u16>> {
        testo::<N>(self.0, z(sotto), nome, RRF_RT_REG_SZ | RRF_RT_REG_EXPAND_SZ | RRF_NOEXPAND)
    }
    pub fn numero_di(&self, sotto: &[u16], nome: &[u16]) -> Option<u32> {
        numero(self.0, z(sotto), nome, 0)
    }
    pub fn nomi_sotto(&self, massimo: u32) -> impl Iterator<Item = Vec<u16>> {
        (0..massimo).map_while(|i| {
            let mut nome = [0u16; 128];
            let mut n = nome.len() as u32;
            // SAFETY: `n` è la grandezza vera di `nome`.
            let r = unsafe { RegEnumKeyExW(self.0, i, nome.as_mut_ptr(), &mut n, null(), null_mut(), null_mut(), null_mut()) };
            (r == ERROR_SUCCESS).then(|| nome[..(n as usize).min(nome.len())].to_vec())
        })
    }
    /// Quando si è scritta l'ultima volta (FILETIME).
    pub fn scritta(&self) -> Option<u64> {
        let mut t = FILETIME::default();
        let n = null_mut::<u32>();
        // SAFETY: si chiede solo la data.
        let r = unsafe { RegQueryInfoKeyW(self.0, null_mut(), n, null(), n, n, n, n, n, n, n, &mut t) };
        (r == ERROR_SUCCESS).then(|| super::sistema::ft(&t))
    }
    fn scrivi(&self, nome: &[u16], tipo: u32, b: &[u8]) -> bool {
        // SAFETY: chiave aperta per scrivere, dati e lunghezza dalla stessa fetta.
        unsafe { RegSetValueExW(self.0, z(nome), 0, tipo, b.as_ptr(), b.len() as u32) == ERROR_SUCCESS }
    }
    pub fn scrivi_numero(&self, nome: &[u16], v: u32) -> bool {
        self.scrivi(nome, REG_DWORD, &v.to_le_bytes())
    }
    pub fn scrivi_binario(&self, nome: &[u16], b: &[u8]) -> bool {
        self.scrivi(nome, REG_BINARY, b)
    }
    pub fn scrivi_testo(&self, nome: &[u16], t: &[u16]) -> bool {
        let b: Vec<u8> = t.iter().flat_map(|c| c.to_le_bytes()).collect();
        self.scrivi(nome, REG_SZ, &b)
    }
    pub fn togli(&self, nome: &[u16]) -> bool {
        // SAFETY: chiave aperta per scrivere.
        matches!(unsafe { RegDeleteValueW(self.0, z(nome)) }, ERROR_SUCCESS | ERROR_FILE_NOT_FOUND)
    }
}
