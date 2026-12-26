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
pub mod integrita;

/// Un rifiuto con il suo codice, uguale a quello che la finestra traduce.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Errore(pub &'static str);

/// Mette in fila numeri little endian, come `struct.pack("<...")`.
pub(crate) fn numeri(uscita: &mut Vec<u8>, valori: &[u32]) {
    valori.iter().for_each(|v| uscita.extend_from_slice(&v.to_le_bytes()));
}

/// Il testo pulito come `strip()` e tagliato a un numero di caratteri.
pub(crate) fn primi(testo: &str, n: usize) -> &str {
    testo.char_indices().nth(n).map_or(testo, |(i, _)| &testo[..i])
}
