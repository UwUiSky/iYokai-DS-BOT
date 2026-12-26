//! ac_driver/rust/servizio/src/elenco.rs
//! =====================================
//! Elenco firmato di schede da DMA, produttori di FPGA, driver vulnerabili e dispositivi di input noti. Prima la firma, poi il
//! testo con regole strette: un solo errore e si scarta tutto. Un elenco più vecchio di uno già visto si rifiuta (W4).
//! Formato in `docs/PROGETTO.md`, costruttore in `strumenti/elenco.py`.
//! Funzioni coperte: D165
use crate::json::da_hex;
use crate::nomi::{CHIAVE, ELENCO_DATA};
use crate::win::cripto::{self, Sha256};
use crate::win::registro;
use alloc::vec::Vec;

/// Chiave pubblica dell'elenco (X || Y), da `strumenti/elenco.py chiavi`. Tutta a zero: l'elenco si ignora e il rapporto lo dice.
static CHIAVE_ELENCO: [u8; 64] = [0; 64];
const BYTE_MAX: usize = 64 * 1024;
const RIGA_MAX: usize = 200;

#[derive(Clone, Copy, PartialEq, Eq, Default)]
pub enum Stato {
    #[default]
    Assente,
    Ok,
    ChiaveNonConfigurata,
    FirmaNonValida,
    FormatoNonValido,
    /// Firmato ma più vecchio: resta quello di prima.
    Vecchio,
}
impl Stato {
    pub fn nome(self) -> &'static str {
        match self {
            Self::Assente => "assente",
            Self::Ok => "ok",
            Self::ChiaveNonConfigurata => "chiave_non_configurata",
            Self::FirmaNonValida => "firma_non_valida",
            Self::FormatoNonValido => "formato_non_valido",
            Self::Vecchio => "vecchio",
        }
    }
}

type Data = [u8; 10];
#[derive(Default)]
pub struct Elenco {
    pub stato: Stato,
    pub data: Data,
    /// Impronta del file intero, per il controllo del server.
    pub sha256: Option<Sha256>,
    pub schede: Vec<(u16, u16)>,
    pub produttori: Vec<u16>,
    pub driver: Vec<Sha256>,
    pub input: Vec<(u16, u16)>,
    /// Chip programmabili che possono fingere un mouse.
    pub chip: Vec<u16>,
}

fn n16(t: &[u8]) -> Option<u16> {
    Some(u16::from_be_bytes(da_hex(t, true)?.try_into().ok()?))
}
fn etichetta(t: &[u8]) -> Option<()> {
    let ok = (1..=32).contains(&t.len()) && t.iter().all(|c| matches!(c, b'a'..=b'z' | b'0'..=b'9' | b'_' | b'-'));
    ok.then_some(())
}
fn data(t: &[u8]) -> Option<Data> {
    let d = Data::try_from(t).ok()?;
    let giusta = |(i, c): (usize, &u8)| if matches!(i, 4 | 7) { *c == b'-' } else { c.is_ascii_digit() };
    d.iter().enumerate().all(giusta).then_some(d)
}
fn metti<T>(v: &mut Vec<T>, massimo: usize, x: T) -> Option<()> {
    (v.len() < massimo).then(|| v.push(x))
}

impl Elenco {
    /// Una riga: campi divisi da UN solo spazio.
    fn riga(&mut self, r: &[u8]) -> Option<()> {
        let campi: Vec<&[u8]> = r.split(|&c| c == b' ').collect();
        match campi[..] {
            [b"data", d] if self.data == Data::default() => self.data = data(d)?,
            [b"dev", v, d, e] => metti(&mut self.schede, 2048, (n16(v)?, n16(d)?)).and(etichetta(e))?,
            [b"ven", v, e] => metti(&mut self.produttori, 256, n16(v)?).and(etichetta(e))?,
            [b"drv", s, e] => metti(&mut self.driver, 4096, da_hex(s, true)?.try_into().ok()?).and(etichetta(e))?,
            [b"inp", v, d, e] => metti(&mut self.input, 1024, (n16(v)?, n16(d)?)).and(etichetta(e))?,
            [b"inc", v, e] => metti(&mut self.chip, 128, n16(v)?).and(etichetta(e))?,
            _ => return None,
        }
        Some(())
    }
    fn corpo(testo: &[u8]) -> Option<Self> {
        let mut e = Self::default();
        let mut righe = testo.strip_suffix(b"\n")?.split(|&c| c == b'\n');
        if righe.next()? != b"IYAC-ELENCO 1" {
            return None;
        }
        for r in righe {
            if r.is_empty() || r.len() > RIGA_MAX {
                return None;
            }
            e.riga(r)?;
        }
        (e.data != Data::default()).then_some(e)
    }
    fn leggi(b: &[u8]) -> Self {
        let con = |stato, sha256| Self { stato, sha256, ..Self::default() };
        // Solo ASCII stampabile e «a capo»; l'ultima riga è la firma.
        let pulito = b.len() <= BYTE_MAX && b.iter().all(|c| matches!(c, b'\n' | 0x20..=0x7E));
        let firma = || {
            let senza = b.strip_suffix(b"\n")?;
            let da = senza.iter().rposition(|&c| c == b'\n')? + 1;
            Some((&b[..da], da_hex(senza[da..].strip_prefix(b"firma ")?, true)?.try_into().ok()?))
        };
        let Some((testo, firma)) = firma().filter(|_| pulito) else { return con(Stato::FormatoNonValido, Some([0; 32])) };
        let sha256 = Some(cripto::sha256(b).unwrap_or_default());
        if CHIAVE_ELENCO == [0; 64] {
            return con(Stato::ChiaveNonConfigurata, sha256);
        }
        if !cripto::firma_valida(&CHIAVE_ELENCO, testo, &firma) {
            return con(Stato::FirmaNonValida, sha256);
        }
        match Self::corpo(testo) {
            Some(e) => Self { stato: Stato::Ok, sha256, ..e },
            None => con(Stato::FormatoNonValido, sha256),
        }
    }
    /// Carica un elenco nuovo. Se è firmato ma più vecchio di quello in uso, o del più nuovo mai visto su questo PC, non cambia nulla.
    pub fn carica(&mut self, b: &[u8]) -> Stato {
        let nuovo = Self::leggi(b);
        if nuovo.stato == Stato::Ok {
            let vista = data_vista();
            if (self.stato == Stato::Ok && nuovo.data < self.data) || vista.is_some_and(|v| nuovo.data < v) {
                return Stato::Vecchio;
            }
            if vista.is_none_or(|v| nuovo.data > v)
                && let Some(k) = registro::crea(CHIAVE)
            {
                let testo: Vec<u16> = nuovo.data.iter().map(|&c| c.into()).chain([0]).collect();
                k.scrivi_testo(ELENCO_DATA, &testo);
            }
        }
        *self = nuovo;
        self.stato
    }
}
/// La data del più nuovo elenco firmato visto su questo PC.
fn data_vista() -> Option<Data> {
    let t = registro::leggi_testo::<32>(CHIAVE, ELENCO_DATA, 0)?;
    let d: Vec<u8> = t.iter().map(|&c| u8::try_from(c).unwrap_or(0)).collect();
    data(d.get(..10)?)
}
