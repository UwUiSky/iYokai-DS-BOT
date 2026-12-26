//! ac_driver/rust/analisi/src/testi.rs
//! ===================================
//! Numeri e testi letti dal firmware: testi a misura fissa, solo ASCII stampabile, valori di fabbrica riconosciuti.
//! Funzioni coperte: SPEC D.18, D237

pub(crate) fn le16(b: &[u8]) -> u32 {
    u32::from(u16::from_le_bytes([b[0], b[1]]))
}
pub(crate) fn le32(b: &[u8]) -> u32 {
    u32::from_le_bytes([b[0], b[1], b[2], b[3]])
}
pub(crate) fn be32(b: &[u8]) -> u32 {
    le32(b).swap_bytes()
}

/// FNV-1a a 32 bit: si parte da `FNV_BASE`.
pub const FNV_BASE: u32 = 2_166_136_261;
pub fn fnv(h: u32, dati: &[u8]) -> u32 {
    dati.iter().fold(h, |h, &b| (h ^ u32::from(b)).wrapping_mul(16_777_619))
}

/// Il nome di un segnale in una tabella `NOMI`.
pub fn nome(nomi: &[(u32, &'static str)], bit: u32) -> &'static str {
    nomi.iter().find(|n| n.0 == bit).map_or("sconosciuto", |n| n.1)
}

/// Confronti senza badare alle maiuscole (solo ASCII).
pub fn inizia_con(s: &[u8], prefisso: &[u8]) -> bool {
    s.get(..prefisso.len()).is_some_and(|t| t.eq_ignore_ascii_case(prefisso))
}
pub fn contiene(s: &[u8], ago: &[u8]) -> bool {
    s.windows(ago.len()).any(|w| w.eq_ignore_ascii_case(ago))
}

#[derive(Clone, Copy)]
pub struct Testo<const N: usize> {
    pub b: [u8; N],
    pub n: usize,
}
impl<const N: usize> Testo<N> {
    pub const VUOTO: Self = Self { b: [0; N], n: 0 };
    pub(crate) fn metti(&mut self, c: u8) {
        self.b[self.n] = if (0x20..0x7F).contains(&c) { c } else { b'?' };
        self.n += 1;
    }
    /// I byte così come sono; `None` se il testo è vuoto o non ci sta.
    pub(crate) fn intero(s: &[u8]) -> Option<Self> {
        (!s.is_empty() && s.len() < N).then(|| Self::tagliato(s))
    }
    /// I byte così come sono, tagliati alla misura.
    pub(crate) fn tagliato(s: &[u8]) -> Self {
        let n = s.len().min(N - 1);
        let mut b = [0; N];
        b[..n].copy_from_slice(&s[..n]);
        Self { b, n }
    }
    pub fn s(&self) -> &[u8] {
        &self.b[..self.n]
    }
    pub(crate) fn senza_spazi(&mut self) {
        while self.n > 0 && self.b[self.n - 1] == b' ' {
            self.n -= 1;
            self.b[self.n] = 0;
        }
    }
    pub(crate) fn vuota(&mut self) {
        *self = Self::VUOTO;
    }
}

/// Cosa fare degli spazi ai lati di un testo.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Spazi {
    Tieni,
    ViaInCoda,
    ViaAiLati,
}

/// Il testo numero `n` (da 1) di una struttura SMBIOS.
pub(crate) fn testo_numero<const N: usize>(testi: &[u8], n: u8, spazi: Spazi) -> Testo<N> {
    let mut t = Testo::VUOTO;
    let Some(s) = usize::from(n).checked_sub(1).and_then(|n| testi.split(|&c| c == 0).nth(n)) else { return t };
    let inizio = if spazi == Spazi::ViaAiLati { s.iter().take_while(|&&c| c == b' ').count() } else { 0 };
    for &c in s[inizio..].iter().take(N - 1) {
        t.metti(c)
    }
    if spazi != Spazi::Tieni {
        t.senza_spazi()
    }
    t
}

pub fn segnaposto(s: &[u8]) -> bool {
    const NOTI: [&str; 18] = [
        "to be filled by o.e.m.",
        "default string",
        "system serial number",
        "not specified",
        "not applicable",
        "none",
        "n/a",
        "na",
        "oem",
        "o.e.m.",
        "invalid",
        "0123456789",
        "123456789",
        "1234567890",
        "base board serial number",
        "chassis serial number",
        "serial number",
        "unknown",
    ];
    s.first().is_none_or(|p| s.iter().all(|c| c == p)) || NOTI.iter().any(|n| s.eq_ignore_ascii_case(n.as_bytes()))
}
