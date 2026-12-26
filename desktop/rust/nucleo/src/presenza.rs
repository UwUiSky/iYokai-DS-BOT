//! desktop/rust/nucleo/src/presenza.rs
//! ===================================
//! Lo stato personalizzato (rich presence): i campi della persona controllati con i limiti di Discord.
//! Funzioni coperte: D.2, D.3, D.4

use serde_json::{Map, Value, json};

use crate::testo::{come_testo, lungo, pulito, spazio, vuoto};

/// Codice e campo che non va (vuoto se è di tutto lo stato).
pub type Rifiuto = (&'static str, &'static str);

fn testo(a: &Value, campo: &'static str) -> Result<Option<Value>, Rifiuto> {
    let v = &a[campo];
    if v.is_null() || v.as_str() == Some("") {
        return Ok(None);
    }
    let t = come_testo(v);
    let t = pulito(&t);
    if (2..=128).contains(&lungo(t)) { Ok(Some(t.into())) } else { Err(("testo_lunghezza", campo)) }
}

/// Il nome di un'immagine dell'applicazione, oppure un indirizzo https.
fn immagine(a: &Value, campo: &'static str) -> Result<Option<Value>, Rifiuto> {
    if vuoto(&a[campo]) {
        return Ok(None);
    }
    let t = come_testo(&a[campo]);
    let t = pulito(&t);
    let storta = lungo(t) > 300 || t.contains(spazio) || (t.contains("://") && !t.starts_with("https://"));
    if storta { Err(("immagine_non_valida", campo)) } else { Ok(Some(t.into())) }
}

fn bottone(v: &Value) -> Option<Value> {
    let (nome, url) = (come_testo(v.get(0)?), come_testo(v.get(1)?));
    let (nome, url) = (pulito(&nome), pulito(&url));
    let giusto = (1..=32).contains(&lungo(nome)) && url.starts_with("https://") && lungo(url) <= 512 && !url.contains(' ');
    giusto.then(|| json!({"label": nome, "url": url}))
}

/// Da ciò che scrive la persona all'attività di Discord. `adesso`: secondi dal 1970.
pub fn costruisci(a: &Value, adesso: i64) -> Result<Value, Rifiuto> {
    let (mut fuori, mut figure) = (Map::new(), Map::new());
    for campo in ["details", "state"] {
        testo(a, campo)?.map(|t| fuori.insert(campo.into(), t));
    }
    for campo in ["large_image", "small_image"] {
        immagine(a, campo)?.map(|t| figure.insert(campo.into(), t));
    }
    for campo in ["large_text", "small_text"] {
        testo(a, campo)?.map(|t| figure.insert(campo.into(), t));
    }
    if !figure.is_empty() {
        fuori.insert("assets".into(), figure.into());
    }
    if !vuoto(&a["bottoni"]) {
        let bottoni = a["bottoni"].as_array().ok_or(("bottone_non_valido", ""))?;
        if bottoni.len() > 2 {
            return Err(("troppi_bottoni", ""));
        }
        let pronti = bottoni.iter().map(bottone).collect::<Option<Vec<_>>>().ok_or(("bottone_non_valido", ""))?;
        fuori.insert("buttons".into(), pronti.into());
    }
    match &a["timer"] {
        Value::String(s) if s == "avvio" => _ = fuori.insert("timestamps".into(), json!({"start": adesso})),
        v if vuoto(v) => {}
        v => {
            let secondi = v.as_i64().or_else(|| pulito(v.as_str()?).parse().ok());
            let secondi = secondi.filter(|s| (1..=7 * 24 * 3600).contains(s)).ok_or(("timer_non_valido", ""))?;
            fuori.insert("timestamps".into(), json!({"end": adesso + secondi}));
        }
    }
    if fuori.is_empty() { Err(("attivita_vuota", "")) } else { Ok(fuori.into()) }
}
