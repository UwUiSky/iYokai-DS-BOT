//! desktop/rust/nucleo/src/impostazioni.rs
//! =======================================
//! Le regole delle impostazioni: indirizzo del servizio, valori delle clip. Un valore storto torna predefinito, mai un errore a metà.
//! Funzioni coperte: D.1, D.15

use serde_json::{Map, Value, json};

use crate::testo::{lungo, pulito};
use crate::{Errore, clip, url};

const CODIFICATORI: [&str; 5] = ["auto", "h264_nvenc", "h264_amf", "h264_qsv", "libx264"];

/// Il servizio si raggiunge solo in https (http solo sul proprio PC, per le prove).
pub fn indirizzo_valido(testo: &str) -> Result<String, Errore> {
    let u = url::leggi(pulito(testo))
        .filter(|u| u.domanda.is_empty() && u.frammento.is_empty())
        .ok_or(Errore("indirizzo_non_valido"))?;
    let locale = matches!(u.host().as_str(), "localhost" | "127.0.0.1");
    if u.schema != "https" && !(u.schema == "http" && locale) {
        return Err(Errore("indirizzo_non_sicuro"));
    }
    Ok(format!("{}://{}{}", u.schema, u.sito, u.percorso.trim_end_matches('/')))
}

pub fn clip_predefinite() -> Map<String, Value> {
    let v = json!({
        "attiva": false, "durata": 60, "fps": 60, "fonte": "schermo", "monitor": 0, "codificatore": "auto", "audio_pc": "",
        "microfono": "", "cartella": "", "durata_rapida": 60, "cartella_buffer": "", "salienti": "auto", "giorni_sessioni": 3,
        "tetto_sessioni_gb": 30
    });
    let Value::Object(m) = v else { unreachable!() };
    m
}

fn clip_valido(chiave: &str, v: &Value) -> bool {
    let (n, s) = (v.as_u64(), v.as_str());
    let uno_di = |valori: &[u32]| n.is_some_and(|n| valori.iter().any(|&v| u64::from(v) == n));
    match chiave {
        "attiva" => v.is_boolean(),
        "durata" => uno_di(&clip::DURATE),
        "durata_rapida" => uno_di(&clip::DURATE_RAPIDE),
        "giorni_sessioni" => uno_di(&[2, 3, 7, 14, 30]),
        "tetto_sessioni_gb" => uno_di(&[10, 30, 60, 120]),
        "fps" => uno_di(&[30, 60]),
        "monitor" => n.is_some_and(|n| n <= 7),
        "salienti" => s.is_some_and(|s| ["auto", "editor", "segna"].contains(&s)),
        "fonte" => s.is_some_and(|s| ["schermo", "finestra"].contains(&s)),
        "codificatore" => s.is_some_and(|s| CODIFICATORI.contains(&s)),
        _ => s.is_some_and(|s| lungo(s) <= 200 && !s.contains(['"', '\0', '\n', '\r'])),
    }
}

/// Le impostazioni delle clip: ogni valore storto, di tipo sbagliato o mancante torna predefinito.
pub fn pulisci_clip(salvate: &Map<String, Value>) -> Map<String, Value> {
    let scelto = |(c, d): (String, Value)| {
        let v = salvate.get(&c).filter(|v| clip_valido(&c, v)).cloned().unwrap_or(d);
        (c, v)
    };
    clip_predefinite().into_iter().map(scelto).collect()
}
