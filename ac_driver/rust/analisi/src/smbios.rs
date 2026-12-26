//! ac_driver/rust/analisi/src/smbios.rs
//! ====================================
//! Tabella SMBIOS: BIOS (tipo 0), seriali, UUID e telaio (tipi 1, 2, 3), modello della scheda. Fa il lavoro di
//! `servizio/smbios_analisi.c` e delle parti SMBIOS di `bios_analisi.c` e `tpm_analisi.c`.
//! Funzioni coperte: SPEC D.18, D187, D205, D237

use crate::testi::{Spazi, Testo, segnaposto, testo_numero};

const STRUTTURE_MAX: usize = 512;

struct Struttura<'a> {
    tipo: u8,
    fissa: &'a [u8],
    testi: &'a [u8],
}

/// Le strutture intere, una dopo l'altra: alla prima rotta ci si ferma.
fn strutture(tab: &[u8]) -> impl Iterator<Item = Struttura<'_>> {
    let mut resto = tab;
    core::iter::from_fn(move || {
        let (tipo, dim) = (*resto.first()?, usize::from(*resto.get(1)?));
        if resto.len() < 4 || dim < 4 {
            return None;
        }
        let (fissa, dopo) = resto.split_at_checked(dim)?;
        let fine = dopo.windows(2).position(|w| w == [0, 0])?;
        resto = &dopo[fine + 2..];
        Some(Struttura { tipo, fissa, testi: &dopo[..=fine] })
    })
    .take(STRUTTURE_MAX)
    .take_while(|s| s.tipo != 127)
}

pub struct Bios {
    pub produttore: Testo<64>,
    pub versione: Testo<64>,
    pub data: Testo<64>,
    /// 0xFF se non indicata.
    pub maggiore: u8,
    pub minore: u8,
}

pub fn bios(tab: &[u8]) -> Option<Bios> {
    let s = strutture(tab).find(|s| s.tipo == 0)?;
    if s.fissa.len() < 0x12 {
        return None;
    }
    let t = |i: usize| testo_numero(s.testi, s.fissa[i], Spazi::Tieni);
    let (maggiore, minore) = if s.fissa.len() >= 0x18 { (s.fissa[0x14], s.fissa[0x15]) } else { (0xFF, 0xFF) };
    Some(Bios { produttore: t(4), versione: t(5), data: t(8), maggiore, minore })
}

/// Produttore e prodotto della scheda madre, se ci sono tutti e due.
pub fn scheda(tab: &[u8]) -> Option<(Testo<64>, Testo<64>)> {
    let s = strutture(tab).find(|s| s.tipo == 2 && s.fissa.len() >= 6)?;
    let t = |i: usize| testo_numero(s.testi, s.fissa[i], Spazi::ViaInCoda);
    let (produttore, prodotto) = (t(4), t(5));
    (produttore.n != 0 && prodotto.n != 0).then_some((produttore, prodotto))
}

/// Bit di `Identita::segnaposto`: valore vuoto o di fabbrica, che non identifica il PC.
pub const SEGNAPOSTO_SISTEMA: u32 = 1;
pub const SEGNAPOSTO_SCHEDA: u32 = 2;
pub const SEGNAPOSTO_UUID: u32 = 4;

#[derive(Default)]
pub struct Identita {
    pub sistema: Option<Testo<65>>,
    pub scheda: Option<Testo<65>>,
    pub uuid: Option<[u8; 16]>,
    /// Byte 5 del tipo 3 senza il bit del lucchetto, 0 se non c'è.
    pub telaio: u8,
    pub segnaposto: u32,
}

/// UUID che alcuni produttori lasciano uguali su ogni scheda, oltre a quelli tutti a 0 o a 0xFF.
fn uuid_di_fabbrica(u: &[u8; 16]) -> bool {
    const NOTI: [[u8; 16]; 4] = [
        [0; 16],
        [0xFF; 16],
        [0x00, 0x02, 0x00, 0x03, 0x00, 0x04, 0x00, 0x05, 0x00, 0x06, 0x00, 0x07, 0x00, 0x08, 0x00, 0x09],
        [0x12, 0x34, 0x56, 0x78, 0x12, 0x34, 0x56, 0x78, 0x90, 0xAB, 0xCD, 0xDE, 0xEF, 0xAA, 0xBB, 0xCC],
    ];
    NOTI.contains(u)
}

/// `None` se non c'è né il sistema né la scheda.
pub fn identita(tab: &[u8]) -> Option<Identita> {
    let mut r = Identita::default();
    for s in strutture(tab) {
        let seriale = |bit: u32, segnaposti: &mut u32| {
            let t: Testo<65> = testo_numero(s.testi, s.fissa[7], Spazi::ViaAiLati);
            *segnaposti |= if segnaposto(t.s()) { bit } else { 0 };
            Some(t)
        };
        match (s.tipo, s.fissa.len()) {
            (1, 8..) if r.sistema.is_none() => {
                r.sistema = seriale(SEGNAPOSTO_SISTEMA, &mut r.segnaposto);
                r.uuid = s.fissa.get(8..0x18).and_then(|u| u.try_into().ok());
                if r.uuid.is_some_and(|u| uuid_di_fabbrica(&u)) {
                    r.segnaposto |= SEGNAPOSTO_UUID
                }
            }
            (2, 8..) if r.scheda.is_none() => r.scheda = seriale(SEGNAPOSTO_SCHEDA, &mut r.segnaposto),
            (3, 6..) if r.telaio == 0 => r.telaio = s.fissa[5] & 0x7F,
            _ => {}
        }
    }
    (r.sistema.is_some() || r.scheda.is_some()).then_some(r)
}
