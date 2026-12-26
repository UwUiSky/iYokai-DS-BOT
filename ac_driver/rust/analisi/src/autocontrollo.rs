//! ac_driver/rust/analisi/src/autocontrollo.rs
//! ===========================================
//! Auto-controllo del servizio: segnali per gli indizi, risposte di Windows sul debugger, confronto del codice in memoria con quello
//! del file (come `servizio/autocontrollo_analisi.c`). Una risposta che manca o un errore non è mai un indizio.
//! Funzioni coperte: SPEC D.18, D237

pub const DEBUGGER: u32 = 0x01;
pub const DEBUG_REMOTO: u32 = 0x02;
pub const DEBUG_PORTA: u32 = 0x04;
pub const DEBUG_OGGETTO: u32 = 0x08;
pub const DEBUG_FLAGS: u32 = 0x10;
/// Il codice in memoria non è quello del file.
pub const INTEGRITA: u32 = 0x20;
const DEBUG_TUTTI: u32 = 0x1F;

pub fn segnali(maschera: u32) -> impl Iterator<Item = &'static str> {
    [(u32::MAX, "servizio_manomesso"), (DEBUG_TUTTI, "debugger_utente_agganciato"), (INTEGRITA, "integrita_servizio_fallita")]
        .into_iter()
        .filter(move |s| maschera & s.0 != 0)
        .map(|s| s.1)
}

pub fn porta_agganciata(porta: Option<usize>) -> bool {
    porta.is_some_and(|p| p != 0)
}
/// Solo STATUS_SUCCESS: STATUS_PORT_NOT_SET vuol dire che non c'è nessun oggetto di debug.
pub fn oggetto_agganciato(stato: i32) -> bool {
    stato == 0
}
pub fn flags_agganciati(flags: Option<u32>) -> bool {
    flags == Some(0)
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Esito {
    Integra,
    Diversa,
    /// Dati mancanti o intervalli storti: non si accusa nessuno.
    NonVerificabile,
}

/// Confronta il codice saltando gli intervalli `(inizio, lunghezza)` che il caricatore può cambiare, in ordine e senza sovrapposizioni.
pub fn confronta(memoria: &[u8], file: &[u8], saltare: &[(usize, usize)]) -> Esito {
    if memoria.is_empty() || memoria.len() != file.len() {
        return Esito::NonVerificabile;
    }
    let mut fine = 0;
    for &(da, n) in saltare {
        if n == 0 || da < fine || da > memoria.len() || n > memoria.len() - da {
            return Esito::NonVerificabile;
        }
        fine = da + n;
    }
    let mut inizio = 0;
    for &(da, n) in saltare.iter().chain(&[(memoria.len(), 0)]) {
        if memoria[inizio..da] != file[inizio..da] {
            return Esito::Diversa;
        }
        inizio = da + n;
    }
    Esito::Integra
}
