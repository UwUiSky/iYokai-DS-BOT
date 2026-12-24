//! ac_driver/rust/analisi/src/lib.rs
//! =================================
//! L'analisi pura dell'AC in Rust: dati che chi bara può falsificare. Niente `unsafe`, niente libreria standard, niente Windows.
//! Ogni file corrisponde a un `servizio/*_analisi.c` e dà gli stessi risultati (`tests/test_ac_rust.py`).
//! Funzioni coperte: SPEC D.18, D237
#![no_std]
#![forbid(unsafe_code)]

pub mod pezzi;
pub mod smbios;
pub mod testi;
pub mod torneo;
