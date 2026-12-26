//! ac_driver/rust/servizio/src/main.rs
//! ===================================
//! Servizio di Windows iYokaiAC (avvio su richiesta, LocalSystem). Una sessione: si controlla, avvia il driver, serve la pipe del
//! Desktop, poi chiude tutto e scarica il driver. `iyac_servizio.exe prova <nonce>` fa un rapporto solo, da riga di comando.
//! Funzioni coperte: D165, D237
#![no_std]
#![no_main]
#![deny(unsafe_code)]

extern crate alloc;

/// Come `format!`, che senza la libreria standard non si collega: il suo codice già pronto vuole la gestione delle eccezioni.
macro_rules! scritto {
    ($($t:tt)*) => {{
        let mut t = alloc::string::String::new();
        let _ = core::fmt::Write::write_fmt(&mut t, format_args!($($t)*)); // su una stringa riesce sempre
        t
    }};
}

#[macro_use]
#[allow(unsafe_code)]
mod win;

mod avvio;
mod bios;
mod contesto;
mod dma;
mod elenco;
mod eventi;
mod hwid;
mod input;
mod json;
mod manomissione;
mod nomi;
mod overlay;
mod pcie;
mod pezzi;
mod pipe;
mod pulizia;
mod rapporto;
mod segreto;
mod sessione;
mod smm;
mod torneo;
mod tpm;

use contesto::Contesto;
use win::sistema::{STD_ERROR_HANDLE, STD_OUTPUT_HANDLE, stampa};
use win::{errore, sc};

const SENZA_DRIVER: u32 = 1068; // ERROR_SERVICE_DEPENDENCY_FAIL

fn servizio() -> u32 {
    if !sc::prepara_ferma() {
        return errore();
    }
    let Some(mut c) = Contesto::apri() else { return SENZA_DRIVER };
    sc::in_corsa();
    let r = pipe::servi(&mut c);
    sc::in_chiusura();
    drop(c);
    if manomissione::manomesso() { nomi::E_MANOMESSO } else { r }
}

fn prova(nonce: Option<&[u8]>) -> i32 {
    let Some(nonce) = nonce.filter(|n| sessione::nonce_valido(n)) else {
        stampa(STD_ERROR_HANDLE, b"uso: iyac_servizio.exe prova <nonce di 64 caratteri esadecimali minuscoli>\n");
        return 2;
    };
    let Some(c) = Contesto::apri() else {
        stampa(STD_ERROR_HANDLE, b"driver non disponibile (serve SYSTEM e il servizio iYokaiAcDrv installato)\n");
        return 1;
    };
    let uscita = if let Some(avviso) = &c.avviso {
        stampa(STD_OUTPUT_HANDLE, avviso);
        3
    } else {
        stampa(STD_OUTPUT_HANDLE, rapporto::costruisci(&c.elenco, nonce, c.firma.as_ref(), nomi::RAPPORTO_MAX).testo());
        0
    };
    stampa(STD_OUTPUT_HANDLE, b"\n");
    uscita
}

/// Chiamata da `win::ingresso` dopo aver limitato le DLL a System32.
fn inizio(argomenti: &[&[u8]]) -> i32 {
    match argomenti {
        [_, b"prova", resto @ ..] => prova(resto.first().copied()),
        _ => sc::esegui(nomi::SERVIZIO, servizio) as i32,
    }
}
