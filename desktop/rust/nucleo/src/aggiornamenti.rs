//! desktop/rust/nucleo/src/aggiornamenti.rs
//! ========================================
//! Aggiornamenti firmati: forma che si firma, firma Ed25519 dell'owner, manifesto del rilascio, confronto delle versioni.
//! Un manifesto con la firma sbagliata, più vecchio dell'ultimo visto o storto non si usa mai.
//! Funzioni coperte: D163, #108

use std::fs::File;
use std::io::{self, Read};
use std::path::Path;

use base64::Engine;
use base64::engine::general_purpose::STANDARD;
use ed25519_dalek::{Signature, VerifyingKey};
use serde_json::Value;
use sha2::{Digest, Sha256};

use crate::Errore;
use crate::testo::primi;

pub const MAX_DIMENSIONE_INSTALLATORE: u64 = 1024 * 1024 * 1024;
const NON_VALIDO: Errore = Errore("manifesto_non_valido");
const FIRMA: Errore = Errore("firma_non_valida");

/// Niente numeri con la virgola: Python e Rust li scrivono diversi, e nei nostri file firmati non ce ne sono.
fn senza_virgola(v: &Value) -> bool {
    match v {
        Value::Number(n) => !n.is_f64(),
        Value::Array(a) => a.iter().all(senza_virgola),
        Value::Object(o) => o.values().all(senza_virgola),
        _ => true,
    }
}

/// La forma che si firma: chiavi in ordine, niente spazi, UTF-8.
pub fn canonico(dati: &Value) -> Result<Vec<u8>, Errore> {
    if !senza_virgola(dati) {
        return Err(Errore("numero_con_virgola"));
    }
    let mut dati = dati.clone();
    dati.sort_all_objects();
    serde_json::to_vec(&dati).map_err(|_| NON_VALIDO)
}

pub fn esadecimale(b: &[u8]) -> String {
    b.iter().map(|b| format!("{b:02x}")).collect()
}
pub fn sha256(b: &[u8]) -> String {
    esadecimale(&Sha256::digest(b))
}
pub fn sha256_file(percorso: &Path) -> io::Result<String> {
    let (mut f, mut h, mut pezzo) = (File::open(percorso)?, Sha256::new(), vec![0; 256 * 1024]);
    loop {
        match f.read(&mut pezzo)? {
            0 => return Ok(esadecimale(&h.finalize())),
            n => h.update(&pezzo[..n]),
        }
    }
}

pub fn build_dei_file(installati: &Value) -> Result<String, Errore> {
    canonico(installati).map(|c| sha256(&c))
}

pub fn verifica_firma(dati: &Value, firma: &str, chiave: &str) -> bool {
    let prova = || -> Option<()> {
        let chiave: [u8; 32] = STANDARD.decode(chiave.trim()).ok()?.try_into().ok()?;
        let firma: [u8; 64] = STANDARD.decode(firma.trim()).ok()?.try_into().ok()?;
        // «strict»: rifiuta anche le chiavi deboli, con cui una firma varrebbe per più messaggi.
        VerifyingKey::from_bytes(&chiave).ok()?.verify_strict(&canonico(dati).ok()?, &Signature::from_bytes(&firma)).ok()
    };
    prova().is_some()
}

/// «1.20.3» come tre numeri, da una a quattro cifre l'uno.
pub fn versione(testo: &str) -> Option<(u32, u32, u32)> {
    let mut parti = testo
        .split('.')
        .map(|p| ((1..=4).contains(&p.len()) && p.bytes().all(|c| c.is_ascii_digit())).then(|| p.parse().ok()).flatten());
    let v = (parti.next()??, parti.next()??, parti.next()??);
    parti.next().is_none().then_some(v)
}

pub(crate) fn e_sha256(testo: &str) -> bool {
    testo.len() == 64 && testo.bytes().all(|c| matches!(c, b'0'..=b'9' | b'a'..=b'f'))
}

/// Due o tre nomi semplici separati da «/», mai «..».
pub fn percorso_valido(p: &str) -> bool {
    let nome = |n: &str| (1..=120).contains(&n.len()) && n.bytes().all(|c| c.is_ascii_alphanumeric() || b"._-".contains(&c));
    !p.contains("..") && (2..=3).contains(&p.split('/').count()) && p.split('/').all(nome)
}

fn file_valido(v: &Value) -> bool {
    v["percorso"].as_str().is_some_and(percorso_valido)
        && v["sha256"].as_str().is_some_and(e_sha256)
        && v["dimensione"].as_u64().is_some_and(|d| (1..=MAX_DIMENSIONE_INSTALLATORE).contains(&d))
        && v["nome"].as_str().is_some_and(|n| n.to_lowercase().ends_with(".exe"))
}

fn campo_versione(m: &Value, nome: &str) -> Option<(u32, u32, u32)> {
    m[nome].as_str().and_then(versione)
}

/// Il manifesto del servizio: prima la firma, poi il canale e la forma.
pub fn controlla_manifesto(manifesto: &Value, firma: Option<&str>, canale: &str, chiave: &str) -> Result<(), Errore> {
    if chiave.is_empty() {
        return Err(Errore("nessuna_chiave"));
    }
    if !manifesto.is_object() || !firma.is_some_and(|f| verifica_firma(manifesto, f, chiave)) {
        return Err(FIRMA);
    }
    let giusto = manifesto["canale"].as_str() == Some(canale)
        && campo_versione(manifesto, "versione").is_some()
        && campo_versione(manifesto, "minima").is_some()
        && manifesto["firmato_il"].as_u64().is_some_and(|t| t > 0)
        && manifesto["file"].as_array().is_some_and(|f| !f.is_empty() && f.iter().all(file_valido));
    if giusto { Ok(()) } else { Err(NON_VALIDO) }
}

#[derive(Debug, PartialEq, Eq)]
pub struct Giudizio {
    pub stato: &'static str,
    /// Vuote se il programma è già aggiornato.
    pub note: String,
}

/// Mai tornare indietro: né a una versione più vecchia, né a un manifesto firmato prima dell'ultimo già visto.
pub fn valuta(m: &Value, corrente: &str, lingua: &str, ultima_firma: u64, reinstalla: bool) -> Result<Giudizio, Errore> {
    let (offerta, minima) = (campo_versione(m, "versione").ok_or(NON_VALIDO)?, campo_versione(m, "minima").ok_or(NON_VALIDO)?);
    if m["firmato_il"].as_u64().ok_or(NON_VALIDO)? < ultima_firma {
        return Err(Errore("manifesto_vecchio"));
    }
    let adesso = versione(corrente);
    if adesso.is_some_and(|a| offerta < a || (offerta == a && !reinstalla)) {
        return Ok(Giudizio { stato: "aggiornato", note: String::new() });
    }
    let nota = |l: &str| m["note"][l].as_str().filter(|n| !n.is_empty());
    let note = nota(lingua).or_else(|| nota(lingua.split('-').next()?)).or_else(|| nota("it")).unwrap_or_default();
    let stato = if adesso.is_none_or(|a| a < minima) { "obbligatorio" } else { "disponibile" };
    Ok(Giudizio { stato, note: primi(note, 600).into() })
}
