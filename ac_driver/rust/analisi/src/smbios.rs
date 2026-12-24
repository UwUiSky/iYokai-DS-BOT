//! ac_driver/rust/analisi/src/smbios.rs
//! ====================================
//! BIOS da SMBIOS tipo 0 (come `servizio/smbios_analisi.c`).
//! Funzioni coperte: SPEC D.18, D187, D237

use crate::testi::{Testo, testo_numero};

/// Produttore, versione e data, poi versione maggiore e minore (0xFF se manca).
pub fn tipo0(tab: &[u8]) -> Option<([Testo<64>; 3], u8, u8)> {
    let mut r = tab;
    for _ in 0..512 {
        let (tipo, dim) = (*r.first()?, usize::from(*r.get(1)?));
        if r.len() < 4 || dim < 4 {
            return None;
        }
        let (f, dopo) = r.split_at_checked(dim)?;
        let q = dopo.windows(2).position(|w| w == [0, 0])?;
        if tipo == 0 {
            if dim < 0x12 {
                return None;
            }
            let t = |i: usize| testo_numero::<64>(&dopo[..=q], f[i], false);
            let (a, b) = if dim >= 0x18 { (f[0x14], f[0x15]) } else { (0xFF, 0xFF) };
            return Some(([t(4), t(5), t(8)], a, b));
        }
        if tipo == 127 {
            return None;
        }
        r = &dopo[q + 2..];
    }
    None
}
