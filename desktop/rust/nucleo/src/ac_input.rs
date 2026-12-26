//! desktop/rust/nucleo/src/ac_input.rs
//! ===================================
//! Tempi e movimento di mouse e controller per il servizio dell'AC. Le misure sono quelle del servizio stesso (`iyac-analisi`).
//! Funzioni coperte: D197, #179

use iyac_analisi::movimento::DISPOSITIVI_MAX;
pub use iyac_analisi::movimento::{Movimento, RISULTATO_BYTE, Statistiche};
use iyac_analisi::testi;

use crate::testo::numeri;

const MAGIA: u32 = 0x314E_4941; // "AIN1"
const DURATA_MAX_MS: u32 = 60_000;

pub fn fnv(dati: &[u8], inizio: u32) -> u32 {
    testi::fnv(inizio, dati)
}

pub struct Dispositivo {
    pub vid: u32,
    pub pid: u32,
    pub id: u32,
    pub tipo: u32,
    pub s: Statistiche,
}

/// La struttura fissa `IYAC_AIN_RISULTATO`: le voci non usate restano a zero. `None` se durata o numero non valgono.
pub fn impacchetta(durata_ms: u32, dispositivi: &[Dispositivo], scartati: u32) -> Option<Vec<u8>> {
    if !(1..=DURATA_MAX_MS).contains(&durata_ms) || dispositivi.len() > DISPOSITIVI_MAX {
        return None;
    }
    let mut b = Vec::with_capacity(RISULTATO_BYTE);
    numeri(&mut b, &[MAGIA, RISULTATO_BYTE as u32, durata_ms, dispositivi.len() as u32, scartati]);
    for Dispositivo { vid, pid, id, tipo, s } in dispositivi {
        numeri(&mut b, &[*vid, *pid, *id, *tipo, s.rapporti, s.intervalli, s.media_us, s.cv_x1000, s.min_us, s.tratti]);
        numeri(&mut b, &[s.lineari, s.acc_costante, s.scatti, s.inversioni, s.uguali, s.movimenti]);
    }
    b.resize(RISULTATO_BYTE, 0);
    Some(b)
}

/// VID, PID e impronta dal nome del dispositivo; 0 se mancano. L'impronta 0 è dell'input mandato da un programma.
pub fn vid_pid_id(nome: &str) -> (u32, u32, u32) {
    let alto = nome.to_uppercase();
    let campo = |tag: &str| {
        let cifre = alto.split_once(tag).and_then(|(_, r)| r.get(..4)).filter(|c| c.bytes().all(|b| b.is_ascii_hexdigit()));
        cifre.and_then(|c| u32::from_str_radix(c, 16).ok()).unwrap_or(0)
    };
    let utf16: Vec<u8> = alto.encode_utf16().flat_map(u16::to_le_bytes).collect();
    (campo("VID_"), campo("PID_"), fnv(&utf16, testi::FNV_BASE).max(1))
}
