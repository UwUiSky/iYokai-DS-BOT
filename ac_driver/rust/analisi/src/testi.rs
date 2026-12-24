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

/// Il testo numero `n` (da 1) di una struttura SMBIOS.
pub(crate) fn testo_numero<const N: usize>(testi: &[u8], n: u8, togli_spazi: bool) -> Testo<N> {
    let mut t = Testo::VUOTO;
    let Some(mut s) = (n > 0).then(|| testi.split(|&c| c == 0).nth(usize::from(n) - 1)).flatten() else { return t };
    if togli_spazi {
        while let [b' ', resto @ ..] = s {
            s = resto
        }
    }
    for &c in s.iter().take(N - 1) {
        t.metti(c)
    }
    if togli_spazi {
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
