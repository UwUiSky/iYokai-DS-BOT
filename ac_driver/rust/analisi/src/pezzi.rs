//! ac_driver/rust/analisi/src/pezzi.rs
//! ===================================
//! Banchi di RAM, processore, monitor, schermi e dischi (come `servizio/pezzi_analisi.c`).
//! Funzioni coperte: SPEC D.18, D231, D235, D237

use crate::testi::{Spazi, Testo, le16, le32, segnaposto, testo_numero};

pub const RAM_MAX: usize = 16;
pub const EDID_MAX: usize = 1024;
pub const SCHERMI_BYTE: usize = 12 + 8 * 16;

struct Struttura<'a> {
    tipo: u8,
    fissa: &'a [u8],
    testi: &'a [u8],
}

struct Strutture<'a> {
    tab: &'a [u8],
    pos: usize,
}
impl<'a> Iterator for Strutture<'a> {
    type Item = Struttura<'a>;
    fn next(&mut self) -> Option<Struttura<'a>> {
        let r = self.tab.get(self.pos..)?;
        let (tipo, dim) = (*r.first()?, usize::from(*r.get(1)?));
        if r.len() < 4 || tipo == 127 || dim < 4 {
            return None;
        }
        let (fissa, dopo) = r.split_at_checked(dim)?;
        let q = dopo.windows(2).position(|w| w == [0, 0]).unwrap_or(dopo.len().saturating_sub(1));
        self.pos += dim + q + 2;
        Some(Struttura { tipo, fissa, testi: &dopo[..(q + 1).min(dopo.len())] })
    }
}

#[derive(Clone, Copy)]
pub struct Ram {
    pub modello: Testo<41>,
    pub seriale: Testo<65>,
    pub mb: u32,
}

pub fn ram(tab: &[u8], out: &mut [Ram]) -> usize {
    let banchi = Strutture { tab, pos: 0 }.filter(|s| s.tipo == 17 && s.fissa.len() >= 0x1B).filter_map(|s| {
        let mb = match le16(&s.fissa[0x0C..]) {
            0 => return None,
            0x7FFF if s.fissa.len() >= 0x20 => le32(&s.fissa[0x1C..]) & 0x7FFF_FFFF,
            0xFFFF => 0,
            m if m & 0x8000 != 0 => (m & 0x7FFF) / 1024,
            m => m,
        };
        let (lungo, mut seriale) = (
            testo_numero::<65>(s.testi, s.fissa[0x1A], Spazi::ViaAiLati),
            testo_numero::<65>(s.testi, s.fissa[0x18], Spazi::ViaAiLati),
        );
        let mut modello = Testo::VUOTO;
        for &c in lungo.s().iter().take(40) {
            modello.metti(c)
        }
        if segnaposto(seriale.s()) || [&b"SerNum"[..], b"No DIMM", b"Empty"].iter().any(|p| seriale.s().starts_with(p)) {
            seriale.vuota()
        }
        Some(Ram { modello, seriale, mb })
    });
    out.iter_mut().zip(banchi).map(|(o, r)| *o = r).count()
}

pub fn cpu_uguale(tab: &[u8], firma: u32) -> i32 {
    let mut esito = -1;
    for s in (Strutture { tab, pos: 0 }).filter(|s| s.tipo == 4 && s.fissa.len() >= 0x10 && s.fissa[5] == 3) {
        match le32(&s.fissa[8..]) {
            0 | 0xFFFF_FFFF => {}
            d if d == firma => return 1,
            _ => esito = 0,
        }
    }
    esito
}

pub struct Edid {
    pub valido: bool,
    pub modello: [u8; 7],
    pub seriale: Option<(u32, Testo<14>)>,
    pub nome: Testo<14>,
}

fn blocchi(e: &[u8]) -> &[u8] {
    let Some(&estensioni) = e.get(126) else { return &[] };
    let n = (e.len() / 128).min(EDID_MAX / 128).min(1 + usize::from(estensioni));
    &e[..128 * n]
}
fn somma_giusta(b: &[u8]) -> bool {
    b.iter().fold(0u8, |s, &x| s.wrapping_add(x)) == 0
}

fn edid_testo(e: &[u8], tipo: u8) -> Testo<14> {
    let mut t = Testo::VUOTO;
    if let Some(d) = e[54..126].chunks_exact(18).find(|d| d[..4] == [0, 0, 0, tipo]) {
        for &c in d[5..].iter().take_while(|&&c| c != 0x0A && c != 0) {
            t.metti(c)
        }
        t.senza_spazi();
    }
    t
}

pub fn edid(grezzo: &[u8]) -> Option<Edid> {
    let e = blocchi(grezzo);
    if e.is_empty() {
        return None;
    }
    let codice = u16::from_be_bytes([e[8], e[9]]);
    let mut modello = [b'?'; 7];
    for (i, m) in modello[..3].iter_mut().enumerate() {
        let l = (codice >> (10 - 5 * i) & 0x1F) as u8;
        if (1..=26).contains(&l) {
            *m = b'A' + l - 1
        }
    }
    for (i, m) in modello[3..].iter_mut().enumerate() {
        *m = b"0123456789ABCDEF"[(le16(&e[10..]) >> (12 - 4 * i) & 15) as usize]
    }
    let mut testo = edid_testo(e, 0xFF);
    if segnaposto(testo.s()) {
        testo.vuota()
    }
    let numero = match le32(&e[12..]) {
        0x0101_0101 | 0xFFFF_FFFF => 0,
        n => n,
    };
    Some(Edid {
        valido: e[..8] == [0, 255, 255, 255, 255, 255, 255, 0] && e.chunks_exact(128).all(somma_giusta),
        modello,
        seriale: (numero != 0 || testo.n != 0).then_some((numero, testo)),
        nome: edid_testo(e, 0xFC),
    })
}

pub fn edid_struttura(grezzo: &[u8], out: &mut [u8; EDID_MAX]) -> usize {
    let e = blocchi(grezzo);
    if e.is_empty() {
        return 0;
    }
    let o = &mut out[..e.len()];
    o.copy_from_slice(e);
    o[8..18].fill(0);
    for d in o[54..126].chunks_exact_mut(18) {
        if d[..3] == [0, 0, 0] && (d[3] == 0xFF || d[3] == 0xFC) {
            d[5..].fill(0)
        }
    }
    o[127] = 0;
    for b in o[128..].chunks_exact_mut(128) {
        b[127] = 0;
        if b[0] != 2 {
            continue;
        }
        let (fine, mut p) = (usize::from(b[2]).min(127), 4);
        while p < fine {
            let n = usize::from(b[p] & 0x1F);
            if p + 1 + n > 127 {
                break;
            }
            if b[p] >> 5 == 3 && n >= 5 && b[p + 1..p + 4] == [3, 0x0C, 0] {
                b[p + 4..p + 6].fill(0)
            }
            p += 1 + n;
        }
    }
    e.len()
}

pub fn schermi_validi(r: &[u8]) -> bool {
    if r.len() != SCHERMI_BYTE || le32(r) != 0x3148_4353 || le32(&r[4..]) as usize != SCHERMI_BYTE {
        return false;
    }
    let n = le32(&r[8..]) as usize;
    n <= 8
        && r[12..].chunks_exact(16).enumerate().all(|(i, s)| {
            if i >= n {
                s.iter().all(|&b| b == 0)
            } else {
                s[..3].iter().all(u8::is_ascii_uppercase)
                    && s[3..7].iter().all(|c| matches!(c, b'0'..=b'9' | b'A'..=b'F'))
                    && s[7] == 0
                    && le32(&s[12..]) <= 0xFF
                    && (le32(&s[8..]) != 0 || le32(&s[12..]) != 0)
            }
        })
}

pub fn nvme(log: &[u8]) -> Option<(u64, u64, u64)> {
    let l = log.get(..512)?;
    if l.iter().all(|&b| b == 0) || l.iter().all(|&b| b == 0xFF) {
        return None;
    }
    let num = |p: usize| Some((u64::from_le_bytes(l[p..p + 8].try_into().ok()?), l[p + 8..p + 16].iter().all(|&b| b == 0)));
    let ((scritti, a), (cicli, b), (ore, c)) = (num(48)?, num(112)?, num(128)?);
    (a && b && c).then_some((ore, cicli, scritti))
}
