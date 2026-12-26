//! desktop/rust/nucleo/src/ac_overlay.rs
//! =====================================
//! L'inventario degli overlay per il servizio dell'AC: programmi noti, giudizio sulle finestre, voci «overlay» di Discord, struttura
//! fissa. Il file dei dati si legge con lo stesso codice del servizio, così le posizioni coincidono sempre.
//! Funzioni coperte: D188, D197

use std::fs::File;
use std::io::Read;
use std::path::Path;

pub use iyac_analisi::overlay::copertura;
use iyac_analisi::overlay::{self, AIUTANTE_BYTE, Dati, FINESTRE_MAX, VOCI_MAX, corrisponde};
use serde_json::Value;

use crate::Errore;
use crate::testo::{numeri, primi};

const MAGIA: u32 = 0x3155_4941; // "AIU1"
const CAMPO: usize = 64;
const TESTO: usize = 48;
const FILE_MAX: usize = 256 * 1024;
const FLAG_VALIDI: u32 = 0x1F;
const SOGLIA_COPERTURA: u32 = 50;
/// Le catture di prova di un giro, e la finestra più grande che si prova.
pub const CATTURE_MAX: u32 = 4;
pub const PUNTI_MAX: i64 = 4096 * 2304;
pub const FINESTRE_TENUTE: usize = FINESTRE_MAX;
const NUMERO: Errore = Errore("numero");

#[derive(Clone, Default)]
pub struct Programma {
    pub nome: String,
    pub exe: Vec<String>,
    pub cartelle: Vec<String>,
}

pub fn carica_dati(testo: &str) -> Vec<Programma> {
    let mut dati = Box::new(Dati::VUOTI);
    dati.carica(testo.as_bytes());
    let s = |b: &[u8]| String::from_utf8_lossy(b).into_owned();
    let legge = |p: &overlay::Programma| Programma {
        nome: s(p.nome.s()),
        exe: p.exe.iter().map(|e| s(e.s())).collect(),
        cartelle: p.cartelle.iter().map(|c| s(c.s())).collect(),
    };
    dati.programmi.iter().map(legge).collect()
}

pub fn programma_noto(programmi: &[Programma], exe: &str) -> Option<usize> {
    programmi.iter().position(|p| p.exe.iter().any(|m| corrisponde(m.as_bytes(), exe.as_bytes())))
}

pub fn esito_cattura(riuscita: bool, campioni: u32, non_neri: u32) -> i32 {
    overlay::cattura_esito(riuscita, campioni, non_neri) as i32
}

/// Dallo stile della finestra: WS_EX_LAYERED e WS_EX_TRANSPARENT insieme, WS_EX_TOPMOST.
pub fn flag_finestra(affinita: u32, copre: u32, stile: i64, noto: bool) -> u32 {
    let (strati, attraversa, sopra) = (stile & 0x80000 != 0, stile & 0x20 != 0, stile & 0x8 != 0);
    [
        (affinita != 0, overlay::F_ESCLUSA_CATTURA),
        (copre >= SOGLIA_COPERTURA, overlay::F_COPRE_GIOCO),
        (strati && attraversa, overlay::F_TRASPARENTE),
        (sopra, overlay::F_IN_PRIMO_PIANO),
        (noto, overlay::F_PROGRAMMA_NOTO),
    ]
    .iter()
    .filter(|f| f.0)
    .fold(0, |tutti, f| tutti | f.1)
}

/// Si tiene solo ciò che conta: esclusa dalla cattura, oppure trasparente e sopra il gioco.
pub fn interessa(flags: u32) -> bool {
    const SOPRA: u32 = overlay::F_TRASPARENTE | overlay::F_COPRE_GIOCO;
    flags & overlay::F_ESCLUSA_CATTURA != 0 || flags & SOPRA == SOPRA
}

#[derive(Clone, PartialEq, Debug)]
pub struct Voce {
    pub chiave: String,
    pub valore: String,
    /// 0 altro, 1 booleano, 2 numero, 3 testo.
    pub tipo: i32,
}

fn valore(v: &Value) -> (String, i32) {
    let semplice = |s: &str| s.len() < TESTO && s.bytes().all(|c| (0x20..0x7F).contains(&c));
    match v {
        Value::Bool(b) => (b.to_string(), 1),
        Value::Number(n) if n.to_string().len() < TESTO => (n.to_string(), 2),
        Value::String(s) if semplice(s) => (s.clone(), 3),
        _ => ("?".into(), 0),
    }
}

/// Solo le voci con «overlay» nel nome, a ogni livello: il resto del file non esce. Voci tenute e quante scartate.
pub fn impostazioni_overlay(testo: &str) -> (Vec<Voce>, u32) {
    let (mut voci, mut scartate) = (Vec::new(), 0);
    let Ok(radice) = serde_json::from_str::<Value>(primi(testo, FILE_MAX)) else { return (voci, 0) };
    let mut pila = vec![&radice];
    while let Some(nodo) = pila.pop() {
        match nodo {
            Value::Array(a) => pila.extend(a.iter().rev()),
            Value::Object(o) => {
                for (chiave, v) in o {
                    if v.is_array() || v.is_object() {
                        pila.push(v)
                    }
                    if !chiave.to_lowercase().contains("overlay") {
                        continue;
                    }
                    if voci.len() >= VOCI_MAX {
                        scartate += 1;
                        continue;
                    }
                    let (valore, tipo) = valore(v);
                    voci.push(Voce { chiave: chiave.clone(), valore, tipo });
                }
            }
            _ => {}
        }
    }
    (voci, scartate)
}

/// Il settings.json dell'utente: il primo trovato tra le cartelle note, con la posizione del suo programma.
pub fn leggi_impostazioni(programmi: &[Programma], roaming: &Path) -> Option<(Vec<Voce>, usize)> {
    programmi.iter().enumerate().find_map(|(i, p)| {
        p.cartelle.iter().find_map(|c| {
            let (f, mut b) = (File::open(roaming.join(c).join("settings.json")).ok()?, Vec::new());
            f.take(FILE_MAX as u64).read_to_end(&mut b).ok()?;
            Some((impostazioni_overlay(&String::from_utf8_lossy(&b)).0, i))
        })
    })
}

#[derive(Clone, Default)]
pub struct Finestra {
    pub hwnd: u64,
    pub pid: u32,
    pub flags: u32,
    pub affinita: u32,
    pub copre: u32,
    pub cattura: i32,
    pub exe: String,
    pub classe: String,
}

pub struct Inventario<'a> {
    pub gioco_visto: bool,
    pub finestre: &'a [Finestra],
    pub voci: &'a [Voce],
    pub lette: bool,
    /// L'overlay a cui appartengono le impostazioni, -1 se nessuno.
    pub programma: i32,
    pub scartate: u32,
}

/// ASCII stampabile a misura fissa, chiuso dallo zero: il resto diventa «?», il troppo si taglia.
fn testo(b: &mut Vec<u8>, s: &str, campo: usize) {
    let fine = b.len() + campo;
    b.extend(s.chars().take(campo - 1).map(|c| if (' '..='~').contains(&c) { c as u8 } else { b'?' }));
    b.resize(fine, 0);
}

/// La struttura fissa `IYAC_AIU_RISULTATO`. Oltre i tetti si conta in `scartate` e si tiene il resto.
pub fn impacchetta(i: &Inventario) -> Result<Vec<u8>, Errore> {
    let finestre = &i.finestre[..i.finestre.len().min(FINESTRE_MAX)];
    let voci = &i.voci[..i.voci.len().min(VOCI_MAX)];
    let in_piu = |tutte: usize, tenute: usize| (tutte - tenute).try_into().unwrap_or(u32::MAX);
    if i.programma < -1 {
        return Err(NUMERO);
    }
    let mut b = Vec::with_capacity(AIUTANTE_BYTE);
    let scartate = i.scartate.saturating_add(in_piu(i.finestre.len(), finestre.len()));
    numeri(&mut b, &[MAGIA, AIUTANTE_BYTE as u32, i.gioco_visto.into(), finestre.len() as u32, scartate, i.lette.into()]);
    numeri(&mut b, &[i.programma as u32, voci.len() as u32, in_piu(i.voci.len(), voci.len())]);
    for v in voci {
        if !(0..=3).contains(&v.tipo) {
            return Err(NUMERO);
        }
        testo(&mut b, &v.chiave, TESTO);
        testo(&mut b, &v.valore, TESTO);
        numeri(&mut b, &[v.tipo as u32]);
    }
    b.resize(AIUTANTE_BYTE - 160 * FINESTRE_MAX, 0);
    for f in finestre {
        if f.flags > FLAG_VALIDI || f.copre > 100 || !(-1..=2).contains(&f.cattura) {
            return Err(NUMERO);
        }
        b.extend_from_slice(&f.hwnd.to_le_bytes());
        numeri(&mut b, &[f.pid, f.flags, f.affinita, f.copre, f.cattura as u32]);
        testo(&mut b, &f.exe, CAMPO);
        testo(&mut b, &f.classe, CAMPO);
        numeri(&mut b, &[0]);
    }
    b.resize(AIUTANTE_BYTE, 0);
    Ok(b)
}
