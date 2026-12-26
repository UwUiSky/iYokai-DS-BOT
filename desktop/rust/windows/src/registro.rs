//! desktop/rust/windows/src/registro.rs
//! ====================================
//! Le poche voci del registro che il programma legge e scrive: identificativo del PC, avvio con Windows, vecchia installazione.
//! Funzioni coperte: D183, D198, #189

use std::io;
use std::ptr::null_mut;

use windows_sys::Win32::System::Registry::{
    HKEY, HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE, REG_SZ, RRF_NOEXPAND, RRF_RT_ANY, RRF_RT_REG_EXPAND_SZ, RRF_RT_REG_SZ,
    RegDeleteKeyValueW, RegDeleteKeyW, RegGetValueW, RegSetKeyValueW,
};

use crate::{largo, testo};

const VALORE_MAX: usize = 4096;

#[derive(Clone, Copy)]
pub enum Radice {
    Utente,
    Macchina,
}

impl Radice {
    fn chiave(self) -> HKEY {
        match self {
            Self::Utente => HKEY_CURRENT_USER,
            Self::Macchina => HKEY_LOCAL_MACHINE,
        }
    }
}

fn esito(codice: u32) -> io::Result<()> {
    if codice == 0 { Ok(()) } else { Err(io::Error::from_raw_os_error(codice as i32)) }
}

pub fn c_e(radice: Radice, chiave: &str, valore: &str) -> bool {
    let (chiave, valore) = (largo(chiave), largo(valore));
    let (tipo, dati, n) = (null_mut(), null_mut(), null_mut());
    unsafe { RegGetValueW(radice.chiave(), chiave.as_ptr(), valore.as_ptr(), RRF_RT_ANY, tipo, dati, n) == 0 }
}

pub fn leggi(radice: Radice, chiave: &str, valore: &str) -> io::Result<String> {
    let (chiave, valore, mut b, mut n) = (largo(chiave), largo(valore), [0u16; VALORE_MAX], 2 * VALORE_MAX as u32);
    let (tipi, dati) = (RRF_RT_REG_SZ | RRF_RT_REG_EXPAND_SZ | RRF_NOEXPAND, b.as_mut_ptr().cast());
    esito(unsafe { RegGetValueW(radice.chiave(), chiave.as_ptr(), valore.as_ptr(), tipi, null_mut(), dati, &mut n) })?;
    Ok(testo(&b))
}

/// Si scrive solo nella parte dell'utente.
pub fn scrivi(chiave: &str, valore: &str, contenuto: &str) -> io::Result<()> {
    let (chiave, valore, contenuto) = (largo(chiave), largo(valore), largo(contenuto));
    let n = 2 * contenuto.len() as u32;
    esito(unsafe { RegSetKeyValueW(HKEY_CURRENT_USER, chiave.as_ptr(), valore.as_ptr(), REG_SZ, contenuto.as_ptr().cast(), n) })
}

pub fn togli_valore(chiave: &str, valore: &str) -> io::Result<()> {
    esito(unsafe { RegDeleteKeyValueW(HKEY_CURRENT_USER, largo(chiave).as_ptr(), largo(valore).as_ptr()) })
}

/// Solo una chiave senza altre chiavi dentro.
pub fn togli_chiave(chiave: &str) -> io::Result<()> {
    esito(unsafe { RegDeleteKeyW(HKEY_CURRENT_USER, largo(chiave).as_ptr()) })
}
