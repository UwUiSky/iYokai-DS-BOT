//! desktop/rust/nucleo/src/tornei_punteggio.rs
//! ===========================================
//! Il punteggio dallo stato che CS2 stesso manda (Game State Integration): mai la memoria del gioco.
//! Funzioni coperte: D166

use std::num::NonZeroU16;

use serde_json::{Value, json};

use crate::testo::{come_testo, primi, pulito, vuoto};

/// Il file `gamestate_integration_iyokai.cfg` da mettere nella cartella cfg del gioco (lo copia la persona).
pub fn testo_configurazione_gsi(porta: NonZeroU16, token: &str) -> String {
    let token: String = token.chars().filter(|&c| c.is_alphanumeric() || c == '-' || c == '_').collect();
    format!(
        r#""iYokai Desktop"
{{
    "uri"       "http://127.0.0.1:{porta}/"
    "timeout"   "5.0"
    "buffer"    "0.1"
    "throttle"  "0.5"
    "heartbeat" "30.0"
    "auth"
    {{
        "token" "{token}"
    }}
    "data"
    {{
        "provider"            "1"
        "map"                 "1"
        "player_id"           "1"
    }}
}}
"#
    )
}

/// Da 0 a 999, anche scritto come testo.
pub fn punti(v: &Value) -> Option<i64> {
    let n = v.as_i64().or_else(|| v.as_f64().map(|n| n as i64)).or_else(|| pulito(v.as_str()?).parse().ok());
    n.filter(|n| (0..=999).contains(n))
}

/// Il punteggio di chi gioca, dal suo lato. `None` se manca qualcosa o se sta guardando un altro.
pub fn estrai_cs2(d: &Value) -> Option<Value> {
    let (mappa, giocatore, fornitore) = (d["map"].as_object()?, d["player"].as_object()?, d["provider"].as_object()?);
    let steam = |o: &serde_json::Map<String, Value>| o.get("steamid").map(|s| come_testo(s).into_owned());
    if steam(giocatore) != steam(fornitore) {
        return None;
    }
    let punti_di = |squadra: &str| punti(mappa.get(squadra)?.get("score")?);
    let (ct, t) = (punti_di("team_ct"), punti_di("team_t"));
    let (lato, mio, avversario) = match giocatore.get("team")?.as_str()? {
        "CT" => ("ct", ct?, t?),
        "T" => ("t", t?, ct?),
        _ => return None,
    };
    let campo = |nome: &str, n: usize| {
        mappa.get(nome).filter(|v| !vuoto(v)).map_or_else(String::new, |v| primi(&come_testo(v), n).to_owned())
    };
    let (fase, nome) = (campo("phase", 30), campo("name", 60));
    let ridotta = json!({"phase": fase, "name": nome, "team_ct": {"score": ct}, "team_t": {"score": t}});
    Some(json!({"fase": fase, "mappa": nome, "lato": lato, "mio": mio, "avversario": avversario, "payload": {"map": ridotta}}))
}
