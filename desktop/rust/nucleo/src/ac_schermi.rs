//! desktop/rust/nucleo/src/ac_schermi.rs
//! =====================================
//! Come rispondono i monitor sul canale DDC/CI: solo modello, un'impronta e un numero, mai il seriale.
//! Funzioni coperte: D235, #187

use iyac_analisi::pezzi::SCHERMI_BYTE;
use iyac_analisi::testi::{FNV_BASE, fnv};

use crate::testo::numeri;

const MAGIA: u32 = 0x3148_4353; // "SCH1"
pub const SCHERMI_MAX: usize = 8;

/// Modello del monitor, impronta del modello detto via DDC, numero del controllore.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Voce(pub String, pub u32, pub u32);

/// «GSM5B7F» dall'ID del dispositivo di Windows (`\\?\DISPLAY#GSM5B7F#...`): tre lettere e quattro cifre esadecimali.
pub fn modello_da_id(id: &str) -> Option<String> {
    let alto = id.to_ascii_uppercase();
    alto.match_indices("DISPLAY#").find_map(|(i, tag)| {
        let m = alto.get(i + tag.len()..i + tag.len() + 7)?;
        let giusto = m.as_bytes()[..3].iter().all(u8::is_ascii_uppercase) && m.as_bytes()[3..].iter().all(u8::is_ascii_hexdigit);
        (giusto && alto[i + tag.len() + 7..].starts_with('#')).then(|| m.into())
    })
}

/// Il testo dentro `model(...)`, da 1 a 64 byte.
fn modello_ddc(capacita: &[u8]) -> Option<&[u8]> {
    (0..capacita.len()).find_map(|i| {
        let resto = capacita[i..].split_at_checked(5).filter(|(t, _)| t.eq_ignore_ascii_case(b"model"))?.1;
        let dentro = dopo_spazi(resto).strip_prefix(b"(")?;
        let n = dentro.iter().position(|c| b"()".contains(c))?;
        ((1..=64).contains(&n) && dentro[n] == b')').then(|| &dentro[..n])
    })
}

/// Gli spazi come li intende Python: anche la tabulazione verticale, che `trim_ascii` non conta.
fn spazio(c: &&u8) -> bool {
    matches!(c, 9..=13 | b' ')
}
fn dopo_spazi(s: &[u8]) -> &[u8] {
    &s[s.iter().take_while(spazio).count()..]
}
fn senza_spazi(s: &[u8]) -> &[u8] {
    let s = dopo_spazi(s);
    &s[..s.len() - s.iter().rev().take_while(spazio).count()]
}

/// Una riga per il servizio, o `None` se il monitor non ha detto niente di utile.
pub fn voce(id: &str, capacita: Option<&[u8]>, controllore: Option<u32>) -> Option<Voce> {
    let modello = modello_da_id(id)?;
    let nome = senza_spazi(capacita.and_then(modello_ddc).unwrap_or_default()).to_ascii_lowercase();
    let impronta = if nome.is_empty() { 0 } else { fnv(FNV_BASE, &nome).max(1) };
    let numero = controllore.unwrap_or(0) & 0xFF;
    (impronta != 0 || numero != 0).then_some(Voce(modello, impronta, numero))
}

/// La struttura fissa `IYAC_SCHERMI`: le voci non usate restano a zero.
pub fn impacchetta(voci: &[Voce]) -> Vec<u8> {
    let voci = &voci[..voci.len().min(SCHERMI_MAX)];
    let mut b = Vec::with_capacity(SCHERMI_BYTE);
    numeri(&mut b, &[MAGIA, SCHERMI_BYTE as u32, voci.len() as u32]);
    for Voce(modello, impronta, numero) in voci {
        let mut nome = [0; 8];
        nome.iter_mut().zip(modello.bytes()).for_each(|(n, c)| *n = c);
        b.extend_from_slice(&nome);
        numeri(&mut b, &[*impronta, *numero]);
    }
    b.resize(SCHERMI_BYTE, 0);
    b
}
