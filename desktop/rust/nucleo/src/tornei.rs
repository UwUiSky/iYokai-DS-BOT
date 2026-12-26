//! desktop/rust/nucleo/src/tornei.rs
//! =================================
//! Le risposte del servizio sui tornei, controllate e ripulite campo per campo: niente di strano arriva alla finestra.
//! Funzioni coperte: D164, D166, D197

use serde_json::{Value, json};

use crate::Errore;
use crate::testo::{come_testo, data_iso, primi, pulito, vuoto};

const NON_VALIDA: Errore = Errore("risposta_non_valida");
type Esito<T> = Result<T, Errore>;

fn intero(v: &Value) -> Esito<u64> {
    v.as_u64().filter(|&n| n < 1 << 53).ok_or(NON_VALIDA)
}
fn testo(v: &Value, massimo: usize) -> Esito<&str> {
    v.as_str().filter(|t| !pulito(t).is_empty()).map(|t| primi(t, massimo)).ok_or(NON_VALIDA)
}
/// Da 1 a `massimo` caratteri ASCII di quelli ammessi.
fn sigla(testo: &str, massimo: usize, ammesso: fn(u8) -> bool) -> bool {
    (1..=massimo).contains(&testo.len()) && testo.bytes().all(ammesso)
}

/// Una data ISO del servizio in secondi. Senza fuso si intende UTC.
pub fn epoca(testo: &str) -> Esito<f64> {
    data_iso(testo).map(|us| us as f64 / 1e6).ok_or(NON_VALIDA)
}
fn data(v: &Value) -> Esito<Option<f64>> {
    if v.is_null() { Ok(None) } else { epoca(&come_testo(v)).map(Some) }
}

/// Versione, documenti (testo semplice, mai HTML), partner e giorni di conservazione.
pub fn dichiarazione_valida(d: &Value) -> Esito<Value> {
    let versione = d.get("versione").map(come_testo).ok_or(NON_VALIDA)?;
    if !sigla(&versione, 80, |c| c.is_ascii_alphanumeric() || b"_.:-".contains(&c)) {
        return Err(NON_VALIDA);
    }
    let mut documenti = Vec::new();
    if let Some(grezzi) = d["documenti"].as_object() {
        if grezzi.len() > 10 {
            return Err(NON_VALIDA);
        }
        for (tipo, t) in grezzi {
            let giusto = sigla(tipo, 40, |c| c.is_ascii_lowercase() || c.is_ascii_digit() || b"_.-".contains(&c));
            let t = t.as_str().filter(|_| giusto).ok_or(NON_VALIDA)?;
            if !pulito(t).is_empty() {
                documenti.push(json!({"tipo": tipo, "testo": primi(t, 300_000)}))
            }
        }
    }
    let partner = d["partner"].as_array().into_iter().flatten().take(20);
    let partner: Vec<_> = partner.filter_map(Value::as_str).map(|p| primi(p, 60)).collect();
    let giorni = d["giorni"].as_u64().filter(|g| (1..=3650).contains(g)).unwrap_or(0);
    Ok(json!({"versione": versione, "documenti": documenti, "partner": partner, "giorni": giorni}))
}

pub fn torneo_valido(t: &Value) -> Esito<Value> {
    let partita = &t["match_attivo"];
    let partita = if partita.is_object() { &partita["id"] } else { partita };
    let regole = if vuoto(&t["regole"]) { "" } else { t["regole"].as_str().ok_or(NON_VALIDA)? };
    Ok(json!({
        "id": intero(&t["id"])?,
        "nome": testo(&t["nome"], 100)?,
        "gioco": testo(&t["gioco"], 60)?,
        "regole": primi(regole, 100_000),
        "match_attivo": if partita.is_null() { None } else { Some(intero(partita)?) },
        "dichiarazione": dichiarazione_valida(&t["dichiarazione"])?,
        "ac_richiesto": t["ac_richiesto"] == true,
        "inizio_previsto": data(&t["inizio_previsto"])?,
        "fine_prevista": data(&t["fine_prevista"])?,
        "riavvio_alle": data(&t["riavvio_alle"])?,
        "consenso_entro": data(&t["consenso_entro"])?,
        // Solo il servizio può dire che la persona ha accettato l'anticheat di questo torneo.
        "consenso_ac": t["consenso"]["anticheat"]["stato"] == "valido",
    }))
}

/// Esclusi, chiusi e ora del servizio. Mancanti: vuoti, perché un bot più vecchio non li manda.
pub fn flusso_valido(d: &Value) -> Esito<(Value, Value, Option<f64>)> {
    let elenco = |nome: &str| d[nome].as_array().filter(|e| e.len() <= 50);
    let Some((esclusi, chiusi)) = elenco("esclusi").zip(elenco("chiusi")) else { return Ok((json!([]), json!([]), None)) };
    let escluso = |e: &Value| {
        let motivo = if vuoto(&e["motivo"]) { "-" } else { testo(&e["motivo"], 40)? };
        let con_la_squadra = e["con_la_squadra"] == true;
        Ok(
            json!({"torneo": intero(&e["torneo"])?, "nome": testo(&e["nome"], 100)?, "con_la_squadra": con_la_squadra, "motivo": motivo}),
        )
    };
    let chiuso = |c: &Value| Ok(json!({"id": intero(&c["id"])?, "nome": testo(&c["nome"], 100)?}));
    let esclusi = esclusi.iter().filter(|e| e.is_object()).map(escluso).collect::<Esito<Vec<_>>>()?;
    let chiusi = chiusi.iter().filter(|c| c.is_object()).map(chiuso).collect::<Esito<Vec<_>>>()?;
    let ora = &d["ora_server"];
    Ok((esclusi.into(), chiusi.into(), if vuoto(ora) { None } else { Some(epoca(&come_testo(ora))?) }))
}
