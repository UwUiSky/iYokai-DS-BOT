//! ac_driver/rust/analisi/src/lib.rs
//! =================================
//! L'analisi pura dell'AC in Rust: dati che chi bara può falsificare. Niente `unsafe`, niente libreria standard, niente Windows.
//! Ogni file fa il lavoro di un `servizio/*_analisi.c` e dà gli stessi risultati (`tests/test_ac_rust.py`).
//! Funzioni coperte: SPEC D.18, D237
#![no_std]
#![forbid(unsafe_code)]

pub mod autocontrollo;
pub mod dma;
pub mod identita;
pub mod input;
pub mod movimento;
pub mod overlay;
pub mod pcie;
pub mod pezzi;
pub mod smbios;
pub mod smm;
pub mod tcg;
pub mod testi;
pub mod torneo;
pub mod tpm;
