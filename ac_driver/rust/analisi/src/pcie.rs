//! ac_driver/rust/analisi/src/pcie.rs
//! ==================================
//! I 4 KB di configurazione di una funzione PCI Express: catena delle capacità, collegamento confrontato con la porta sopra (sta nel
//! chipset e una scheda non lo falsa), sonde a tempi casuali. Fa il lavoro di `servizio/pcie_analisi.c`.
//! Funzioni coperte: SPEC D.18, D189, D190, D237

use crate::testi::{FNV_BASE, fnv, le16, le32};

pub const BYTE: usize = 4096;
pub const CAPACITA_MAX: usize = 32;
/// Più passi di così in 3 KB non ci stanno: è un anello.
const CATENA_PASSI: usize = 96;

const TIPO_ENDPOINT: u32 = 0;
const TIPO_LEGACY: u32 = 1;
const TIPO_ROOT_PORT: u32 = 4;
const TIPO_SWITCH_GIU: u32 = 6;
const TIPO_PCIE_PCI: u32 = 7;
const TIPO_RC_ENDPOINT: u32 = 9;

pub const CAP_AER: u32 = 0x0001;
pub const CAP_DSN: u32 = 0x0003;
pub const CAP_ATS: u32 = 0x000F;
pub const CAP_SRIOV: u32 = 0x0010;

#[derive(Clone, Copy, Default)]
pub struct Collegamento {
    pub velocita: u32,
    pub larghezza: u32,
}

#[derive(Clone, Copy, Default)]
pub struct Sriov {
    pub abilitato: bool,
    pub totali: u32,
    pub attivi: u32,
    pub offset: u32,
    pub passo: u32,
    pub id_vf: u32,
}

#[derive(Clone, Copy, Default)]
pub struct Info {
    /// Byte letti, 0 se erano meno di 256.
    pub lunghezza: usize,
    /// Capacità PCI Express nei primi 256 byte.
    pub ha_pcie: bool,
    pub tipo_porta: u32,
    pub massimo: Collegamento,
    pub corrente: Collegamento,
    pub spazio_esteso: bool,
    /// Nessuna capacità estesa.
    pub catena_vuota: bool,
    /// Puntatore fuori dai 4 KB, non allineato o anello.
    pub catena_rotta: bool,
    capacita: [(u32, u32); CAPACITA_MAX],
    n: usize,
    /// ATS: c'è, e se è acceso.
    pub ats: Option<bool>,
    /// DSN: c'è, e se è tutto zero.
    pub dsn_zero: Option<bool>,
    /// AER: stato degli errori non correggibili e correggibili.
    pub aer: Option<(u32, u32)>,
    pub vpd: bool,
    /// Registro ROM dell'header 0: valore, se c'è.
    pub rom: Option<u32>,
    pub sriov: Option<Sriov>,
    /// Impronta delle coppie (id, offset) di tutte le capacità: per il profilo di laboratorio.
    pub firma: u32,
    /// Il collegamento massimo sta dentro ciò che il blocco Xilinx serie 7 sa fare (Gen2, al più x8).
    pub xilinx7: bool,
}

impl Info {
    /// Coppie (id, offset) delle capacità estese.
    pub fn capacita(&self) -> &[(u32, u32)] {
        &self.capacita[..self.n]
    }
    /// Già accesa dal firmware: noi non la accendiamo mai.
    pub fn rom_abilitata(&self) -> bool {
        self.rom.is_some_and(|r| r & 1 != 0)
    }
}

fn firma(h: u32, id: u32, offset: usize) -> u32 {
    fnv(fnv(h, &(id as u16).to_le_bytes()), &(offset as u16).to_le_bytes())
}

/// Le capacità standard come (id, offset), al più 48.
fn capacita_standard(cfg: &[u8]) -> impl Iterator<Item = (u8, usize)> {
    let mut p = if cfg[6] & 0x10 != 0 { usize::from(cfg[0x34] & 0xFC) } else { 0 };
    core::iter::from_fn(move || {
        let qui = p;
        (qui >= 0x40).then(|| {
            p = usize::from(cfg[qui + 1] & 0xFC);
            (cfg[qui], qui)
        })
    })
    .take(48)
}

pub fn analizza(cfg: &[u8]) -> Info {
    let mut r = Info::default();
    let cfg = &cfg[..cfg.len().min(BYTE)];
    if cfg.len() < 256 {
        return r;
    }
    r.lunghezza = cfg.len();
    r.firma = FNV_BASE;
    for (id, dove) in capacita_standard(cfg) {
        r.firma = firma(r.firma, id.into(), dove);
        r.vpd |= id == 3;
    }
    if cfg[0x0E] & 0x7F == 0 {
        r.rom = Some(le32(&cfg[0x30..])).filter(|&r| !matches!(r, 0 | u32::MAX));
    }
    let Some((_, cap)) = capacita_standard(cfg).find(|c| c.0 == 0x10).filter(|c| c.1 + 0x14 <= 256) else { return r };
    let collegamento = |v: u32| Collegamento { velocita: v & 0xF, larghezza: v >> 4 & 0x3F };
    r.ha_pcie = true;
    r.tipo_porta = le16(&cfg[cap + 2..]) >> 4 & 0xF;
    r.massimo = collegamento(le32(&cfg[cap + 0x0C..]));
    r.corrente = collegamento(le16(&cfg[cap + 0x12..]));
    r.xilinx7 = (1..=2).contains(&r.massimo.velocita) && (1..=8).contains(&r.massimo.larghezza);
    if cfg.len() == BYTE {
        r.spazio_esteso = true;
        r.catena_vuota = matches!(le32(&cfg[0x100..]), 0 | u32::MAX);
        r.catena_rotta = !r.catena_vuota && catena_estesa(cfg, &mut r).is_none();
    }
    r
}

/// Segue le capacità estese; `None` se la catena è rotta (resta ciò che si è letto prima).
fn catena_estesa(cfg: &[u8], r: &mut Info) -> Option<()> {
    let mut visto = [false; BYTE / 4];
    let mut p = 0x100;
    for _ in 0..CATENA_PASSI {
        if p < 0x100 || core::mem::replace(&mut visto[p / 4], true) {
            return None;
        }
        let cap = &cfg[p..];
        let testa = le32(cap);
        let id = testa & 0xFFFF;
        if let Some(posto) = r.capacita.get_mut(r.n) {
            *posto = (id, p as u32);
            r.n += 1;
        }
        r.firma = firma(r.firma, id, p);
        match (id, cap.len()) {
            (CAP_AER, 0x18..) => r.aer = Some((le32(&cap[4..]), le32(&cap[0x10..]))),
            (CAP_AER, _) => r.aer = r.aer.or(Some((0, 0))),
            (CAP_SRIOV, 0x1C..) => {
                r.sriov = Some(Sriov {
                    abilitato: cap[8] & 1 != 0,
                    totali: le16(&cap[0x0E..]),
                    attivi: le16(&cap[0x10..]),
                    offset: le16(&cap[0x14..]),
                    passo: le16(&cap[0x16..]),
                    id_vf: le16(&cap[0x1A..]),
                })
            }
            (CAP_DSN, 12..) => r.dsn_zero = Some(cap[4..12].iter().all(|&b| b == 0)),
            (CAP_ATS, 8..) => r.ats = Some(cap[7] & 0x80 != 0),
            _ => {}
        }
        p = (testa >> 20 & 0xFFC) as usize;
        if p == 0 {
            return Some(());
        }
    }
    None
}

/// Il dispositivo e la porta sopra non vedono lo stesso collegamento.
pub const S_LINK_DIVERSO: u32 = 0x001;
pub const S_PORTA_ASSENTE: u32 = 0x002;
pub const S_TIPO_PORTA_STRANO: u32 = 0x004;
pub const S_CATENA_ROTTA: u32 = 0x008;
pub const S_ATS_ABILITATO: u32 = 0x010;
pub const S_DSN_ZERO: u32 = 0x020;
/// Ha la capacità PCIe ma i 4 KB non si leggono tutti.
pub const S_SPAZIO_TRONCATO: u32 = 0x040;
pub const S_LINK_OLTRE_MASSIMO: u32 = 0x080;
pub const S_SENZA_CATENA: u32 = 0x100;
/// Più funzioni virtuali del massimo, o accese senza offset o passo.
pub const S_SRIOV_INCOERENTE: u32 = 0x200;
pub const S_ROM_ACCESA: u32 = 0x400;

pub const NOMI: [(u32, &str); 11] = [
    (S_LINK_DIVERSO, "link_diverso_dalla_porta"),
    (S_PORTA_ASSENTE, "porta_sopra_non_trovata"),
    (S_TIPO_PORTA_STRANO, "tipo_porta_incoerente"),
    (S_CATENA_ROTTA, "catena_estesa_rotta"),
    (S_ATS_ABILITATO, "ats_abilitato"),
    (S_DSN_ZERO, "dsn_tutto_zero"),
    (S_SPAZIO_TRONCATO, "spazio_esteso_non_letto"),
    (S_LINK_OLTRE_MASSIMO, "link_oltre_il_massimo"),
    (S_SENZA_CATENA, "pcie_senza_capacita_estese"),
    (S_SRIOV_INCOERENTE, "sriov_incoerente"),
    (S_ROM_ACCESA, "rom_gia_abilitata"),
];

/// Maschera di segnali `S_*`. `porta`: la porta sopra, se si è trovata.
pub fn confronta(d: &Info, porta: Option<&Info>) -> u32 {
    if !d.ha_pcie {
        return 0;
    }
    let se = |vero: bool, bit: u32| if vero { bit } else { 0 };
    let sriov_storto =
        d.sriov.is_some_and(|s| s.attivi > s.totali || (s.abilitato && s.attivi != 0 && (s.offset == 0 || s.passo == 0)));
    let s = se(!matches!(d.tipo_porta, TIPO_ENDPOINT | TIPO_LEGACY | TIPO_RC_ENDPOINT | TIPO_PCIE_PCI), S_TIPO_PORTA_STRANO)
        | se(d.corrente.velocita > d.massimo.velocita || d.corrente.larghezza > d.massimo.larghezza, S_LINK_OLTRE_MASSIMO)
        | se(!d.spazio_esteso, S_SPAZIO_TRONCATO)
        | se(d.catena_rotta, S_CATENA_ROTTA)
        | se(d.catena_vuota, S_SENZA_CATENA)
        | se(d.ats == Some(true), S_ATS_ABILITATO)
        | se(d.dsn_zero == Some(true), S_DSN_ZERO)
        | se(sriov_storto, S_SRIOV_INCOERENTE)
        | se(d.rom_abilitata(), S_ROM_ACCESA);
    if d.tipo_porta == TIPO_RC_ENDPOINT {
        return s; // integrato nel chipset: non ha un collegamento verso una porta
    }
    let Some(porta) = porta.filter(|p| p.ha_pcie) else { return s | S_PORTA_ASSENTE };
    s | se(!matches!(porta.tipo_porta, TIPO_ROOT_PORT | TIPO_SWITCH_GIU), S_TIPO_PORTA_STRANO)
        | se(porta.corrente.velocita != d.corrente.velocita || porta.corrente.larghezza != d.corrente.larghezza, S_LINK_DIVERSO)
}

pub const A_NON_CORREGGIBILE: u32 = 1;
pub const A_CORREGGIBILE: u32 = 2;

/// Errori AER della porta a monte: restano segnati finché Windows non li gestisce.
pub fn aer_porta(p: Option<&Info>) -> u32 {
    let (non_correggibili, correggibili) = p.and_then(|p| p.aer).unwrap_or((0, 0));
    let c_e = |v: u32, bit: u32| if matches!(v, 0 | u32::MAX) { 0 } else { bit };
    c_e(non_correggibili, A_NON_CORREGGIBILE) | c_e(correggibili, A_CORREGGIBILE)
}

/// Tra due sonde, da 20 a 179 secondi.
pub fn sonda_attesa_secondi(casuale: u32) -> u32 {
    20 + casuale % 160
}
/// Una sonda su due è falsa: legge un registro riservato, che per norma vale 0.
pub fn sonda_falsa(casuale: u32) -> bool {
    casuale >> 16 & 1 != 0
}

/// ID, revisione, classe e sottosistema: non cambiano mentre il PC è acceso.
pub fn impronta_stabile(cfg: &[u8]) -> u32 {
    if cfg.len() < 0x40 {
        return 0;
    }
    [0x00, 0x08, 0x2C].into_iter().fold(FNV_BASE, |h, da| fnv(h, &cfg[da..da + 4]))
}

/// Sceglie un dword riservato (dopo l'ultima capacità estesa + 0x200): dove, e se risponde 0 come da norma.
pub fn domanda_falsa(cfg: &[u8], info: &Info, casuale: u32) -> Option<(usize, bool)> {
    if !info.spazio_esteso || info.catena_rotta || cfg.len() < BYTE {
        return None;
    }
    let ultima = info.capacita().iter().map(|c| c.1 as usize).fold(0x100, usize::max);
    let da = ultima + 0x200;
    let quanti = BYTE.checked_sub(da)? / 4;
    let dove = da + 4 * (casuale as usize).checked_rem(quanti)?;
    Some((dove, le32(&cfg[dove..]) == 0))
}
