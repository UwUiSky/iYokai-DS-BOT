//! ac_driver/rust/servizio/src/json.rs
//! ===================================
//! Testo JSON con un tetto: ogni stringa è resa sicura (solo ASCII stampabile, il resto `\uXXXX`). Oltre il tetto si smette di
//! scrivere e `troppo` resta acceso.
//! Funzioni coperte: D165
use crate::win::azzera;
use alloc::vec::Vec;
use iyac_analisi::testi::Testo;

pub struct Json {
    b: Vec<u8>,
    tetto: usize,
    pub troppo: bool,
}
impl Drop for Json {
    fn drop(&mut self) {
        azzera(&mut self.b);
    }
}

/// Qualcosa che si scrive come valore JSON.
pub trait Valore {
    fn scrivi(self, j: &mut Json);
}
/// Byte come testo esadecimale.
pub struct Hex<'a>(pub &'a [u8]);
/// Testo largo di Windows, fino allo zero.
pub struct Larga<'a>(pub &'a [u16]);

const CIFRE: &[u8; 16] = b"0123456789abcdef";
fn cifra(v: u16) -> u8 {
    CIFRE[usize::from(v & 15)]
}

impl Json {
    pub fn nuovo(tetto: usize) -> Self {
        Self { b: Vec::with_capacity(tetto), tetto, troppo: false } // tutto subito: spostandosi lascerebbe copie in memoria
    }
    pub fn testo(&self) -> &[u8] {
        &self.b
    }
    pub fn svuota(&mut self) {
        azzera(&mut self.b);
        self.b.clear();
        self.troppo = false;
    }
    /// Toglie la graffa finale per aggiungere altri campi.
    pub fn riapri(&mut self) -> bool {
        self.b.pop_if(|c| *c == b'}').is_some()
    }
    pub fn resta(&self) -> usize {
        self.tetto - self.b.len()
    }
    pub fn grezzo(&mut self, t: impl AsRef<[u8]>) {
        let t = t.as_ref();
        if self.troppo || t.len() > self.resta() {
            self.troppo = true;
            return;
        }
        self.b.extend_from_slice(t);
    }
    fn virgola(&mut self) {
        if !matches!(self.b.last(), None | Some(b'{' | b'[' | b':')) {
            self.grezzo(",");
        }
    }
    fn stringa(&mut self, c: impl Iterator<Item = u16>) {
        self.grezzo("\"");
        for c in c.take_while(|&c| c != 0) {
            match c {
                0x22 | 0x5C => self.grezzo([b'\\', c as u8]),
                0x20..0x7F => self.grezzo([c as u8]),
                _ => self.grezzo([b'\\', b'u', cifra(c >> 12), cifra(c >> 8), cifra(c >> 4), cifra(c)]),
            }
        }
        self.grezzo("\"");
    }
    /// Una voce di una lista.
    pub fn voce(&mut self, v: impl Valore) {
        self.virgola();
        v.scrivi(self);
    }
    /// Un oggetto dentro una lista.
    pub fn og_voce(&mut self, f: impl FnOnce(&mut Self)) {
        self.voce(Og(f));
    }
    /// `"chiave":valore`
    pub fn c(&mut self, chiave: &str, v: impl Valore) {
        self.virgola();
        self.stringa(chiave.bytes().map(u16::from));
        self.grezzo(":");
        v.scrivi(self);
    }
    /// `"chiave":{…}`
    pub fn og(&mut self, chiave: &str, f: impl FnOnce(&mut Self)) {
        self.c(chiave, Og(f));
    }
    /// `"chiave":[…]`
    pub fn li(&mut self, chiave: &str, f: impl FnOnce(&mut Self)) {
        self.c(chiave, Li(f));
    }
}

/// Un oggetto e una lista scritti da una funzione.
pub struct Og<F>(pub F);
pub struct Li<F>(pub F);
impl<F: FnOnce(&mut Json)> Valore for Og<F> {
    fn scrivi(self, j: &mut Json) {
        j.grezzo("{");
        self.0(j);
        j.grezzo("}");
    }
}
impl<F: FnOnce(&mut Json)> Valore for Li<F> {
    fn scrivi(self, j: &mut Json) {
        j.grezzo("[");
        self.0(j);
        j.grezzo("]");
    }
}

impl Valore for u64 {
    fn scrivi(self, j: &mut Json) {
        let (mut b, mut da, mut v) = ([0; 20], 20, self);
        loop {
            da -= 1;
            b[da] = b'0' + (v % 10) as u8;
            v /= 10;
            if v == 0 {
                break;
            }
        }
        j.grezzo(&b[da..]);
    }
}
macro_rules! numeri {
    ($($t:ty),*) => {$(impl Valore for $t {
        fn scrivi(self, j: &mut Json) {
            (self as u64).scrivi(j);
        }
    })*};
}
numeri!(u8, u16, u32, usize);
impl Valore for i32 {
    fn scrivi(self, j: &mut Json) {
        if self < 0 {
            j.grezzo("-");
        }
        self.unsigned_abs().scrivi(j);
    }
}
impl Valore for bool {
    fn scrivi(self, j: &mut Json) {
        j.grezzo(if self { "true" } else { "false" });
    }
}
impl Valore for &[u8] {
    fn scrivi(self, j: &mut Json) {
        j.stringa(self.iter().map(|&b| b.into()));
    }
}
impl Valore for &str {
    fn scrivi(self, j: &mut Json) {
        j.stringa(self.encode_utf16());
    }
}
impl<const N: usize> Valore for &Testo<N> {
    fn scrivi(self, j: &mut Json) {
        self.s().scrivi(j);
    }
}
impl Valore for Larga<'_> {
    fn scrivi(self, j: &mut Json) {
        j.stringa(self.0.iter().copied());
    }
}
impl Valore for Hex<'_> {
    fn scrivi(self, j: &mut Json) {
        j.grezzo("\"");
        for &b in self.0 {
            j.grezzo([cifra(u16::from(b) >> 4), cifra(b.into())]);
        }
        j.grezzo("\"");
    }
}
/// Un'impronta SHA-256.
impl Valore for [u8; 32] {
    fn scrivi(self, j: &mut Json) {
        Hex(&self).scrivi(j);
    }
}
/// `None` diventa `null`.
impl<T: Valore> Valore for Option<T> {
    fn scrivi(self, j: &mut Json) {
        match self {
            Some(v) => v.scrivi(j),
            None => j.grezzo("null"),
        }
    }
}

/// Esadecimale minuscolo, senza virgolette.
pub fn hex(b: &[u8]) -> Vec<u8> {
    b.iter().flat_map(|&b| [cifra(u16::from(b) >> 4), cifra(b.into())]).collect()
}
/// Da esadecimale: tutto il testo, niente altro. `grandi`: ammesse anche le maiuscole.
pub fn da_hex(t: &[u8], grandi: bool) -> Option<Vec<u8>> {
    let cifra = |c: u8| match c {
        b'0'..=b'9' => Some(c - b'0'),
        b'a'..=b'f' => Some(c - b'a' + 10),
        b'A'..=b'F' if grandi => Some(c - b'A' + 10),
        _ => None,
    };
    let (coppie, []) = t.as_chunks::<2>() else { return None };
    coppie.iter().map(|&[a, b]| Some(cifra(a)? << 4 | cifra(b)?)).collect()
}

/// I segnali del rapporto: ogni nome una volta sola.
#[derive(Default)]
pub struct Segnali(Vec<&'static str>);
impl Segnali {
    const MAX: usize = 128;
    pub fn metti(&mut self, nome: &'static str) {
        if !self.0.contains(&nome) && self.0.len() < Self::MAX {
            self.0.push(nome);
        }
    }
    pub fn se(&mut self, vero: bool, nome: &'static str) {
        if vero {
            self.metti(nome);
        }
    }
}
impl Valore for &Segnali {
    fn scrivi(self, j: &mut Json) {
        Li(|j: &mut Json| self.0.iter().for_each(|&s| j.voce(s))).scrivi(j);
    }
}
/// I nomi dei bit accesi, in ordine, come lista.
pub fn bit(maschera: u32, nomi: &'static [(u32, &'static str)]) -> impl Valore {
    Li(move |j: &mut Json| nomi.iter().filter(|n| maschera & n.0 != 0).for_each(|n| j.voce(n.1)))
}
