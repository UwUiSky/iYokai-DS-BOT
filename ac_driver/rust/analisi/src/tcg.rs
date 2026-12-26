//! ac_driver/rust/analisi/src/tcg.rs
//! =================================
//! Registro di avvio TCG: eventi del PCR0 (firmware) e impronte SHA-256 dei PCR 0-7, che il server usa per rifare i PCR.
//! Un registro rotto non dà mai un risultato a metà. Fa il lavoro delle parti TCG di `servizio/bios_analisi.c` e `tpm_analisi.c`.
//! Funzioni coperte: SPEC D.18, D187, D205, D237

use crate::testi::{le16, le32};

pub const SHA1: u32 = 4;
pub const SHA256: u32 = 0xB;
const NO_ACTION: u32 = 3;
const ALGORITMI_MAX: usize = 8;
pub const PCR0_EVENTI_MAX: u32 = 4096;
/// Oltre questi eventi ci si ferma e il risultato è «troncato».
const EVENTI_MAX: usize = 16_384;

struct Evento<'a> {
    pcr: u32,
    tipo: u32,
    impronta: Option<&'a [u8]>,
    dati: &'a [u8],
}

/// Prende i primi `n` byte e sposta avanti l'inizio.
fn prendi<'a>(r: &mut &'a [u8], n: usize) -> Option<&'a [u8]> {
    let (preso, resto) = r.split_at_checked(n)?;
    *r = resto;
    Some(preso)
}

/// Un registro «crypto agile» (Spec ID Event03) con le misure degli algoritmi dichiarati.
struct Registro<'a> {
    eventi: &'a [u8],
    algoritmi: [(u32, usize); ALGORITMI_MAX],
    n: usize,
}

impl<'a> Registro<'a> {
    fn apri(log: &'a [u8]) -> Option<Self> {
        let mut r = log;
        let testa = prendi(&mut r, 32)?;
        let spec = prendi(&mut r, le32(&testa[28..]) as usize)?;
        if le32(&testa[4..]) != NO_ACTION || spec.len() < 29 || !spec.starts_with(b"Spec ID Event03\0") {
            return None;
        }
        let n = le32(&spec[24..]) as usize;
        if !(1..=ALGORITMI_MAX).contains(&n) {
            return None;
        }
        let mut algoritmi = [(0, 0); ALGORITMI_MAX];
        for (a, v) in algoritmi.iter_mut().zip(spec.get(28..28 + 4 * n)?.chunks_exact(4)) {
            *a = (le16(v), le16(&v[2..]) as usize);
            if !(1..=64).contains(&a.1) {
                return None;
            }
        }
        Some(Self { eventi: r, algoritmi, n })
    }

    /// La misura dichiarata: se un algoritmo compare due volte vale l'ultima.
    fn misura(&self, algoritmo: u32) -> Option<usize> {
        self.algoritmi[..self.n].iter().rev().find(|a| a.0 == algoritmo).map(|a| a.1)
    }

    /// Passa ogni evento a `f` con l'impronta di `scelto`. `Some(troncato)` se il registro è sano, `None` se è rotto.
    fn ogni_evento(&self, scelto: u32, mut f: impl FnMut(Evento<'a>) -> Option<()>) -> Option<bool> {
        let mut r = self.eventi;
        for _ in 0..EVENTI_MAX {
            if r.len() < 12 {
                return r.iter().all(|&b| b == 0).then_some(false); // finito, o coda di zeri
            }
            let testa = prendi(&mut r, 12)?;
            let quanti = le32(&testa[8..]) as usize;
            if testa.iter().all(|&b| b == 0) {
                return Some(false);
            }
            if !(1..=self.n).contains(&quanti) {
                return None;
            }
            let mut impronta = None;
            for _ in 0..quanti {
                let algoritmo = le16(prendi(&mut r, 2)?);
                let digest = prendi(&mut r, self.misura(algoritmo)?)?;
                if algoritmo == scelto {
                    impronta = Some(digest)
                }
            }
            let dim = le32(prendi(&mut r, 4)?) as usize;
            f(Evento { pcr: le32(testa), tipo: le32(&testa[4..]), impronta, dati: prendi(&mut r, dim)? })?;
        }
        Some(!r.is_empty())
    }
}

#[derive(Default, Clone, Copy)]
pub struct Pcr0 {
    pub algoritmo: u32,
    pub eventi: u32,
    pub byte: usize,
    pub troncato: bool,
}

impl Pcr0 {
    fn prendi(&mut self, tipo: u32, impronta: &[u8], out: &mut [u8]) {
        let fine = self.byte + 4 + impronta.len();
        if self.eventi >= PCR0_EVENTI_MAX || fine > out.len() {
            self.troncato = true;
            return;
        }
        out[self.byte..self.byte + 4].copy_from_slice(&tipo.to_le_bytes());
        out[self.byte + 4..fine].copy_from_slice(impronta);
        self.byte = fine;
        self.eventi += 1;
    }
}

/// Tipo e impronta di ogni evento del PCR0, in fila dentro `out`; mai il contenuto degli eventi.
pub fn pcr0(log: &[u8], out: &mut [u8]) -> Option<Pcr0> {
    let testa = log.get(..32)?;
    if le32(&testa[28..]) as usize > log.len() - 32 {
        return None;
    }
    let mut p = Pcr0::default();
    let spec = &log[32..32 + le32(&testa[28..]) as usize];
    if le32(&testa[4..]) != NO_ACTION || spec.len() < 29 || !spec.starts_with(b"Spec ID Event03\0") {
        return vecchio(log, out);
    }
    let r = Registro::apri(log)?;
    p.algoritmo = [SHA256, SHA1].into_iter().find(|&a| r.misura(a).is_some())?;
    let troncato = r.ogni_evento(p.algoritmo, |e| {
        if let (0, false, Some(d)) = (e.pcr, e.tipo == NO_ACTION, e.impronta) {
            p.prendi(e.tipo, d, out)
        }
        Some(())
    })?;
    p.troncato |= troncato;
    Some(p)
}

/// Il formato di una volta: solo SHA-1.
fn vecchio(log: &[u8], out: &mut [u8]) -> Option<Pcr0> {
    let (mut r, mut p) = (log, Pcr0 { algoritmo: SHA1, ..Pcr0::default() });
    for _ in 0..EVENTI_MAX {
        if r.is_empty() {
            break;
        }
        let testa = prendi(&mut r, 32)?;
        prendi(&mut r, le32(&testa[28..]) as usize)?;
        let tipo = le32(&testa[4..]);
        if le32(testa) == 0 && tipo != NO_ACTION {
            p.prendi(tipo, &testa[8..28], out)
        }
    }
    p.troncato |= !r.is_empty();
    Some(p)
}

#[derive(Clone, Copy)]
pub struct EventoPcr {
    pub pcr: u8,
    pub digest: [u8; 32],
}

#[derive(Default)]
pub struct Pcr {
    /// Località di avvio (evento StartupLocality), 0 se non c'è.
    pub localita: u8,
    pub eventi: usize,
    pub troncato: bool,
}

/// Le impronte SHA-256 degli eventi dei PCR 0-7.
pub fn pcr_sha256(log: &[u8], out: &mut [EventoPcr]) -> Option<Pcr> {
    let r = Registro::apri(log)?;
    let mut p = Pcr::default();
    if !r.algoritmi[..r.n].contains(&(SHA256, 32)) {
        return None;
    }
    let troncato = r.ogni_evento(SHA256, |e| {
        if e.tipo == NO_ACTION {
            if let (0, Some(&localita)) = (e.pcr, e.dati.strip_prefix(b"StartupLocality\0").and_then(|d| d.first())) {
                p.localita = localita
            }
            return Some(());
        }
        if e.pcr > 7 {
            return Some(());
        }
        let digest = e.impronta?.try_into().ok()?; // un evento di avvio senza SHA-256 da 32 byte: i PCR non si rifanno
        match out.get_mut(p.eventi) {
            Some(o) => {
                *o = EventoPcr { pcr: e.pcr as u8, digest };
                p.eventi += 1
            }
            None => p.troncato = true,
        }
        Some(())
    })?;
    p.troncato |= troncato;
    Some(p)
}
