//! desktop/rust/nucleo/src/tornei_pacchetto.rs
//! ===========================================
//! Il pacchetto di iYokai AC di un torneo: manifesto firmato dall'owner, legato a quel torneo, con l'impronta di ogni file. Il servizio si
//! installa solo dal programma installato in Programmi.
//! Funzioni coperte: D197, #179

use serde_json::Value;

use crate::Errore;
use crate::aggiornamenti::{MAX_DIMENSIONE_INSTALLATORE, e_sha256, percorso_valido, verifica_firma};

const NON_VALIDO: Errore = Errore("pacchetto_non_valido");
const MAX_FILE: usize = 20;
const MAX_VOCI: usize = 200;

fn nome_semplice(n: &str) -> bool {
    (1..=64).contains(&n.len()) && n.bytes().all(|c| c.is_ascii_alphanumeric() || b"._-".contains(&c))
}

/// Percorso del rilascio, impronta, peso e nome sicuro: lo zip del pacchetto, o un eseguibile.
fn file_valido(v: &Value) -> bool {
    v["percorso"].as_str().is_some_and(percorso_valido)
        && v["sha256"].as_str().is_some_and(e_sha256)
        && v["dimensione"].as_u64().is_some_and(|d| (1..=MAX_DIMENSIONE_INSTALLATORE).contains(&d))
        && v["nome"].as_str().and_then(|n| n.strip_suffix(".zip").or_else(|| n.strip_suffix(".exe"))).is_some_and(nome_semplice)
}

/// Un elenco nome -> impronta, non vuoto e sotto il tetto.
fn impronte<'a>(m: &'a Value, campo: &str, massimo: usize) -> Option<&'a serde_json::Map<String, Value>> {
    let valida = |v: &Value| v.as_str().is_some_and(e_sha256);
    m[campo].as_object().filter(|o| (1..=massimo).contains(&o.len()) && o.values().all(valida))
}

/// Prima la forma della risposta, poi la firma, poi il torneo, poi ogni voce.
pub fn controlla(risposta: &Value, torneo: u64, chiave: &str) -> Result<(), Errore> {
    if chiave.is_empty() {
        return Err(Errore("nessuna_chiave"));
    }
    let (m, firma) = (&risposta["manifesto"], risposta["firma"].as_str().ok_or(NON_VALIDO)?);
    if !m.is_object() || !risposta["nonce"].as_str().is_some_and(e_sha256) {
        return Err(NON_VALIDO);
    }
    if !verifica_firma(m, firma, chiave) {
        return Err(Errore("pacchetto_firma_non_valida"));
    }
    if m["torneo"].as_u64() != Some(torneo) {
        return Err(Errore("pacchetto_torneo_diverso"));
    }
    let file = m["file"].as_array().is_some_and(|f| (1..=MAX_FILE).contains(&f.len()) && f.iter().all(file_valido));
    let (installati, contenuto) = (impronte(m, "installati", MAX_FILE), impronte(m, "contenuto", MAX_VOCI));
    let (true, Some(installati), Some(contenuto)) = (file, installati, contenuto) else { return Err(NON_VALIDO) };
    let voce = |p: &String| p.split('/').count() <= 4 && p.split('/').all(nome_semplice);
    let giusto = contenuto.contains_key("installa.ps1")
        && contenuto.keys().all(voce)
        && installati.iter().all(|(p, sha)| contenuto.get(p) == Some(sha));
    if giusto { Ok(()) } else { Err(NON_VALIDO) }
}

/// Un percorso di Windows che parte dal disco, senza `.`, doppie barre e barre dritte. `None` con «..» o uno zero in mezzo.
fn normale(percorso: &str) -> Option<String> {
    let parti: Vec<_> = percorso.split(['\\', '/']).collect();
    let tenute: Vec<_> = parti.iter().copied().filter(|p| !p.is_empty() && *p != ".").collect();
    let disco = percorso.as_bytes().get(1) == Some(&b':') && parti[0].len() == 2;
    (disco && !percorso.contains('\0') && !tenute.contains(&"..")).then(|| tenute.join("\\"))
}

/// Il servizio parla solo con `iYokai.exe` dentro Programmi, dove scrivono solo gli amministratori: mai un interprete Python.
pub fn desktop_installato(exe: &str, programmi: &str) -> Result<String, Errore> {
    let atteso = normale(programmi).map(|p| format!(r"{p}\iYokai\iYokai.exe").to_lowercase());
    let exe = normale(exe).filter(|e| Some(e.to_lowercase()) == atteso);
    exe.ok_or(Errore("desktop_non_installato"))
}
