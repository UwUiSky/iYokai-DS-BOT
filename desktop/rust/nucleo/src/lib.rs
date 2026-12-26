//! desktop/rust/nucleo/src/lib.rs
//! ==============================
//! La logica di iYokai Desktop in Rust: niente `unsafe`, niente finestra, niente Python. Ogni file fa il lavoro del file Python
//! con lo stesso nome e dà gli stessi risultati (`tests/test_desktop_nativo.py`).
//! Funzioni coperte: D237, #189
#![forbid(unsafe_code)]

pub mod ac_input;
pub mod ac_overlay;
pub mod ac_schermi;
pub mod aggiornamenti;
pub mod cartella_sicura;
pub mod clip;
pub mod clip_editor;
pub mod impostazioni;
pub mod integrita;
pub mod libreria;
pub mod notifiche;
pub mod presenza;
pub mod programmi;
pub mod tasti;
pub mod testo;
pub mod tornei;
pub mod tornei_pacchetto;
pub mod tornei_punteggio;
pub mod tornei_sessione;
pub mod url;
pub mod vecchia_installazione;

/// Un rifiuto con il suo codice, uguale a quello che la finestra traduce.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Errore(pub &'static str);
