//! desktop/rust/nucleo/src/tornei_sessione.rs
//! ==========================================
//! La registrazione cifrata di un torneo: catena dei pezzi (toglierne o cambiarne uno si vede), firma con la chiave della sessione,
//! AES-256-GCM legato alla posizione del pezzo. Le stesse regole di `core/tornei/tornei_sessione_logic.py` del bot.
//! Funzioni coperte: D197, #179

use std::fs;
use std::io;
use std::path::Path;

use aes_gcm::aead::{Aead, KeyInit, Payload};
use aes_gcm::{Aes256Gcm, Nonce};
use hmac::{Hmac, Mac};
use sha2::{Digest, Sha256};

use crate::Errore;
use crate::aggiornamenti::{e_sha256, esadecimale};

const INTESTAZIONE: &[u8] = b"IYS1";
const NONCE: usize = 12;
const MAX_PEZZO: u64 = 512 * 1024 * 1024;
const NON_VALIDO: Errore = Errore("pezzo_non_valido");

#[derive(Debug)]
pub enum Guasto {
    Rifiuto(Errore),
    Disco(io::Error),
}
impl From<io::Error> for Guasto {
    fn from(e: io::Error) -> Self {
        Self::Disco(e)
    }
}
impl From<Errore> for Guasto {
    fn from(e: Errore) -> Self {
        Self::Rifiuto(e)
    }
}

fn da_esadecimale(testo: &str) -> Option<Vec<u8>> {
    e_sha256(testo).then(|| (0..64).step_by(2).filter_map(|i| u8::from_str_radix(&testo[i..i + 2], 16).ok()).collect())
}

/// L'anello di un pezzo dipende da quello prima. `precedente` vuoto: il primo.
pub fn catena_successiva(precedente: &str, numero: u32, sha: &str) -> Option<String> {
    let prima = if precedente.is_empty() { vec![0; 32] } else { da_esadecimale(precedente)? };
    let h = Sha256::new().chain_update(prima).chain_update(numero.to_be_bytes()).chain_update(da_esadecimale(sha)?);
    Some(esadecimale(&h.finalize()))
}

fn hmac(chiave: &[u8], dati: &[u8]) -> Vec<u8> {
    let mut h = <Hmac<Sha256> as KeyInit>::new_from_slice(chiave).expect("HMAC accetta ogni lunghezza");
    h.update(dati);
    h.finalize().into_bytes().to_vec()
}
pub fn firma_catena(chiave: &[u8], sessione: u64, numero: u32, catena: &str) -> String {
    let firmante = hmac(chiave, b"iyokai-sessione-firma");
    esadecimale(&hmac(&firmante, format!("{sessione}:{numero}:{catena}").as_bytes()))
}

fn cifrario(chiave: &[u8]) -> Result<Aes256Gcm, Errore> {
    Aes256Gcm::new_from_slice(chiave).map_err(|_| Errore("chiave_non_valida"))
}
/// Lega il testo cifrato alla sessione e alla posizione: un pezzo spostato non si apre.
fn posto(sessione: u64, numero: u32) -> Vec<u8> {
    format!("sessione:{sessione}:{numero}").into_bytes()
}

/// Scrive intestazione, numero casuale e testo cifrato in un file nuovo, poi lo rinomina. Il file in chiaro resta: lo toglie chi chiama.
pub fn cifra_file(chiave: &[u8], sessione: u64, numero: u32, origine: &Path, destinazione: &Path) -> Result<u64, Guasto> {
    if fs::metadata(origine)?.len() > MAX_PEZZO {
        return Err(Errore("pezzo_troppo_grande").into());
    }
    let (cifrario, mut nonce) = (cifrario(chiave)?, [0; NONCE]);
    getrandom::fill(&mut nonce).map_err(|_| Errore("pezzo_non_valido"))?;
    let carico = Payload { msg: &fs::read(origine)?, aad: &posto(sessione, numero) };
    let cifrato = cifrario.encrypt(&Nonce::from(nonce), carico).map_err(|_| NON_VALIDO)?;
    let dati = [INTESTAZIONE, &nonce, &cifrato].concat();
    let temporaneo = destinazione.with_extension("tmp");
    fs::write(&temporaneo, &dati)?;
    fs::rename(&temporaneo, destinazione)?;
    Ok(dati.len() as u64)
}

pub fn decifra_bytes(chiave: &[u8], sessione: u64, numero: u32, dati: &[u8]) -> Result<Vec<u8>, Errore> {
    let (nonce, cifrato) = dati.strip_prefix(INTESTAZIONE).and_then(|d| d.split_first_chunk::<NONCE>()).ok_or(NON_VALIDO)?;
    let carico = Payload { msg: cifrato, aad: &posto(sessione, numero) };
    cifrario(chiave)?.decrypt(&Nonce::from(*nonce), carico).map_err(|_| NON_VALIDO)
}
