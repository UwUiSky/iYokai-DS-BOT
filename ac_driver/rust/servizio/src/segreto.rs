//! ac_driver/rust/servizio/src/segreto.rs
//! ======================================
//! Il torneo e il segreto di questa build. Nel repository è tutto a zero: lo riscrive `strumenti/costruisci.py` nella sua copia.
//! Funzioni coperte: D197
pub const TORNEO: u64 = 0;
/// X || Y || d della chiave della build, con sopra la maschera.
pub static SEGRETO: [u8; 96] = [0; 96];
pub static MASCHERA: [u8; 96] = [0; 96];
#[used]
pub static SALE: [u8; 32] = [0; 32];
