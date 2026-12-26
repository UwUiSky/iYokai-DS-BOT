//! desktop/rust/nucleo/src/integrita.rs
//! ====================================
//! L'integrità dell'installazione: elenco firmato dei file, impronta di ognuno, nessun programma in più accanto a iYokai. Copia fidata
//! di ffmpeg per la modalità torneo.
//! Funzioni coperte: D163, #108

use std::fs;
use std::io::Read;
use std::path::Path;

use serde_json::{Map, Value};

use crate::Errore;
use crate::aggiornamenti::{build_dei_file, sha256_file, verifica_firma};

const ELENCO: &str = "integrita.json";
const FIRMA: &str = "integrita.sig";
const MAX_ELENCO: u64 = 2 * 1024 * 1024;
const MAX_PROBLEMI: usize = 20;
const ESEGUIBILI: [&str; 10] = ["exe", "dll", "pyd", "bat", "cmd", "ps1", "vbs", "js", "scr", "msi"];
const STORTA: Errore = Errore("integrita_storta");
const FFMPEG: Errore = Errore("ffmpeg_non_fidato");

#[derive(Debug, PartialEq, Eq)]
pub struct Esito {
    pub build: String,
    /// Vuoto se è tutto a posto.
    pub problemi: Vec<String>,
}

fn leggi(percorso: &Path) -> Option<Vec<u8>> {
    let mut b = Vec::new();
    fs::File::open(percorso).ok()?.take(MAX_ELENCO + 1).read_to_end(&mut b).ok()?;
    Some(b)
}

/// L'elenco e la firma accanto al programma, ancora da controllare.
fn elenco(cartella: &Path) -> Result<(Value, String), Errore> {
    let manca = Errore("integrita_mancante");
    let grezzo = leggi(&cartella.join(ELENCO)).ok_or(manca)?;
    let firma = leggi(&cartella.join(FIRMA)).and_then(|f| String::from_utf8(f).ok()).filter(|f| f.is_ascii()).ok_or(manca)?;
    if grezzo.len() as u64 > MAX_ELENCO {
        return Err(STORTA);
    }
    Ok((serde_json::from_slice(&grezzo).map_err(|_| STORTA)?, firma))
}

pub fn percorso_sicuro(rel: &str) -> bool {
    !rel.is_empty() && !rel.starts_with('/') && !rel.contains([':', '\\']) && !rel.split('/').any(|p| p == "..")
}

/// Controlla la firma e ogni file. L'elenco dei problemi è corto: al massimo 20 nomi.
pub fn controlla(cartella: &Path, chiave: &str, versione: &str) -> Result<Esito, Errore> {
    let (dati, firma) = elenco(cartella)?;
    let installati =
        dati["installati"].as_object().filter(|i| !i.is_empty() && i.values().all(Value::is_string)).ok_or(STORTA)?;
    let build = dati["build"].as_str().ok_or(STORTA)?;
    if dati["versione"].as_str() != Some(versione) || build_dei_file(&dati["installati"]).as_deref() != Ok(build) {
        return Err(STORTA);
    }
    if !verifica_firma(&dati, &firma, chiave) {
        return Err(Errore("integrita_firma_non_valida"));
    }
    let mut problemi = Vec::new();
    for (rel, sha) in installati {
        if !percorso_sicuro(rel) {
            problemi.push(crate::testo::primi(rel, 80).to_string());
        } else if !uguale(&cartella.join(rel), sha) {
            problemi.push(rel.clone());
        }
    }
    // Un programma in più dove Windows cerca le librerie: solo qui, non in tutto l'albero.
    in_piu(cartella, "", installati, &mut problemi);
    in_piu(&cartella.join("ffmpeg"), "ffmpeg/", installati, &mut problemi);
    problemi.truncate(MAX_PROBLEMI);
    Ok(Esito { build: build.into(), problemi })
}

fn uguale(file: &Path, sha: &Value) -> bool {
    file.is_file() && sha256_file(file).is_ok_and(|s| Some(s.as_str()) == sha.as_str())
}

fn in_piu(posto: &Path, prefisso: &str, installati: &Map<String, Value>, problemi: &mut Vec<String>) {
    let mut nomi: Vec<_> = fs::read_dir(posto).into_iter().flatten().flatten().map(|v| v.path()).collect();
    nomi.sort();
    for file in nomi {
        let nome = file.file_name().unwrap_or_default().to_string_lossy().into_owned();
        let eseguibile = file.extension().is_some_and(|e| ESEGUIBILI.iter().any(|s| e.eq_ignore_ascii_case(s)));
        let rel = format!("{prefisso}{nome}");
        if eseguibile && file.is_file() && !nome.to_lowercase().starts_with("unins") && !installati.contains_key(&rel) {
            problemi.push(rel);
        }
    }
}

/// Copia ffmpeg nella cartella sicura e controlla LA COPIA con l'elenco firmato: da elevati non si lancia altro.
pub fn copia_ffmpeg(cartella: &Path, destinazione: &Path, chiave: &str) -> Result<String, Errore> {
    let (dati, firma) = elenco(cartella).map_err(|_| FFMPEG)?;
    if chiave.is_empty() || !verifica_firma(&dati, &firma, chiave) {
        return Err(FFMPEG);
    }
    for rel in ["ffmpeg/ffmpeg.exe", "ffmpeg.exe"] {
        let (atteso, origine) = (&dati["installati"][rel], cartella.join(rel));
        if !atteso.is_string() || !origine.is_file() {
            continue;
        }
        let copia = destinazione.join("ffmpeg.exe");
        fs::copy(&origine, &copia).map_err(|_| FFMPEG)?;
        if !uguale(&copia, atteso) {
            _ = fs::remove_file(&copia);
            return Err(FFMPEG);
        }
        return copia.into_os_string().into_string().map_err(|_| FFMPEG);
    }
    Err(FFMPEG)
}
