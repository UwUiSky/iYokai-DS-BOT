//! desktop/rust/nucleo/src/libreria.rs
//! ===================================
//! Le regole del programma: codice del dispositivo, nome, pagine del pannello che il lettore può aprire, link che escono, testo dei
//! comandi da copiare e ricerca tra i comandi.
//! Funzioni coperte: D.1-D.11, D.13

use base64::Engine;
use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use serde_json::Value;
use unicode_properties::{GeneralCategoryGroup, UnicodeGeneralCategory};

use crate::aggiornamenti::sha256;
use crate::impostazioni::indirizzo_valido;
use crate::testo::{come_testo, con_virgola, data_iso, di_parola, lungo, primi, pulito, spazio, una_riga, vuoto};
use crate::url::{Url, con_percento, leggi, senza_percento};
use crate::{Errore, testo};

const PANNELLO: Errore = Errore("indirizzo_pannello_non_valido");
const DATI: Errore = Errore("dati_non_validi");
const MAX_GRIGLIA: usize = 6;

/// Il codice del dispositivo nasce qui e non lascia mai il PC: il servizio riceve solo la sua impronta. `None` se Windows non dà
/// numeri a caso.
pub fn nuovo_codice_dispositivo() -> Option<String> {
    let mut caso = [0; 32];
    getrandom::fill(&mut caso).ok()?;
    Some(format!("dsk_{}", URL_SAFE_NO_PAD.encode(caso)))
}
pub fn impronta(codice: &str) -> String {
    sha256(codice.as_bytes())
}

/// Da 1 a 40 caratteri: lettere, cifre, spazio, `.()-_`; il primo è una lettera o una cifra.
pub fn nome_valido(nome: &str) -> Result<String, Errore> {
    let nome = una_riga(nome);
    let ammesso = |c: char| di_parola(c) || " .()-".contains(c);
    let giusto = lungo(&nome) <= 40 && nome.starts_with(char::is_alphanumeric) && nome.chars().all(ammesso);
    if giusto { Ok(nome) } else { Err(Errore("nome_non_valido")) }
}

fn https(testo: &str) -> Option<Url<'_>> {
    leggi(testo).filter(Url::https)
}

/// La pagina del pannello per il lettore: https, lo stesso sito del servizio, solo `/hub/guarda/...` o `/hub/griglia`.
pub fn pagina_del_pannello(base: &str, url: &str) -> Result<String, Errore> {
    let (origine, u) = (https(base).ok_or(PANNELLO)?, https(url).ok_or(PANNELLO)?);
    let percorso = senza_percento(u.percorso);
    let nostra = percorso.starts_with("/hub/guarda/") || percorso == "/hub/griglia";
    let giusta =
        nostra && !percorso.contains("..") && u.frammento.is_empty() && u.sito.to_lowercase() == origine.sito.to_lowercase();
    if giusta { Ok(url.into()) } else { Err(PANNELLO) }
}

/// `https://sito[:porta]/` in minuscolo, o vuoto: la vista allora non lascia navigare.
pub fn origine_del_pannello(base: &str) -> String {
    https(base).map_or_else(String::new, |u| format!("https://{}/", u.sito.to_lowercase()))
}
pub fn navigazione_consentita(base: &str, url: &str) -> bool {
    let origine = origine_del_pannello(base);
    !origine.is_empty() && lungo(url) <= 4000 && origine_del_pannello(url) == origine
}

/// Un link che si apre nel browser di sistema: solo https, corto.
pub fn link_esterno_valido(link: &str) -> bool {
    lungo(link) <= 2000 && https(link).is_some()
}
/// «Apri su Twitch» e «Apri su Kick»: solo quei due siti.
pub fn link_piattaforma_valido(link: &str) -> bool {
    https(link).is_some_and(|u| {
        let host = u.host();
        matches!(host.strip_prefix("www.").unwrap_or(&host), "twitch.tv" | "kick.com")
    })
}

/// La pagina della wiki di un comando: «gruppo comando» diventa `/wiki/gruppo/comando`.
pub fn url_wiki(base: &str, percorso: &str) -> Result<Option<String>, Errore> {
    let percorso = pulito(percorso).to_lowercase();
    if !percorso.split(' ').all(|p| (1..=60).contains(&lungo(p)) && p.chars().all(|c| di_parola(c) || c == '-')) {
        return Ok(None);
    }
    Ok(Some(format!("{}/wiki/{}", indirizzo_valido(base)?, percorso.replace(' ', "/"))))
}

/// La griglia con i canali scelti: da 1 a 6, senza doppioni.
pub fn url_griglia(base: &str, canali: &[(String, String)]) -> Result<String, Errore> {
    let mut scelti: Vec<&(String, String)> = Vec::new();
    for c in canali {
        if !matches!(c.0.as_str(), "twitch" | "kick") || c.1.is_empty() {
            return Err(DATI);
        }
        if !scelti.contains(&c) {
            scelti.push(c)
        }
    }
    match scelti.len() {
        0 => return Err(DATI),
        n if n > MAX_GRIGLIA => return Err(Errore("griglia_piena")),
        _ => {}
    }
    let voci: Vec<_> = scelti.iter().map(|(p, c)| format!("c={}", con_percento(&format!("{p}:{c}")))).collect();
    pagina_del_pannello(base, &format!("{}/hub/griglia?{}", base.trim_end_matches('/'), voci.join("&")))
}

/// Da quanti minuti è in onda una diretta. `ora`: microsecondi dal 1970.
pub fn minuti_in_onda(iniziata: &str, ora: i64) -> Option<i64> {
    Some((ora - data_iso(iniziata)?).div_euclid(60_000_000).max(0))
}

/// Codice e nome dell'opzione che non va.
pub type RifiutoComando = (&'static str, String);

/// Su una riga sola: a capo, controlli e caratteri invisibili diventano spazi, così nel testo non c'è mai un Invio.
pub fn valore_pulito(testo: &str) -> String {
    let invisibile = |c: char| {
        spazio(c) || matches!(c.general_category_group(), GeneralCategoryGroup::Other | GeneralCategoryGroup::Separator)
    };
    let pulito: String = testo.chars().map(|c| if invisibile(c) { ' ' } else { c }).collect();
    primi(&una_riga(&pulito), 500).into()
}

/// Un numero scritto dalla persona, nella forma da mettere nel comando.
fn numero(valore: &str, opzione: &Value, intero: bool) -> Option<String> {
    let (scritto, n) = if intero {
        let n: i64 = valore.parse().ok()?;
        (n.to_string(), n as f64)
    } else {
        let n: f64 = valore.replace(',', ".").parse().ok().filter(|n: &f64| n.is_finite())?;
        (con_virgola(n), n)
    };
    let limite = |nome: &str| opzione[nome].as_f64();
    (limite("minimo").is_none_or(|m| m <= n) && limite("massimo").is_none_or(|m| n <= m)).then_some(scritto)
}

/// Il valore controllato sul tipo dell'opzione: scelte, numeri nei limiti, vero o falso.
pub fn valore_valido(opzione: &Value, valore: &str) -> Result<String, RifiutoComando> {
    let scelto = match (opzione["scelte"].as_array().filter(|s| !s.is_empty()), opzione["tipo"].as_str()) {
        (Some(scelte), _) => {
            let trovata = scelte.iter().find(|s| come_testo(&s["nome"]) == valore || come_testo(&s["valore"]) == valore);
            trovata.map(|s| come_testo(&s["nome"]).into_owned())
        }
        (None, Some(tipo @ ("integer" | "number"))) => numero(valore, opzione, tipo == "integer"),
        (None, Some("boolean")) => Some(valore.to_lowercase()).filter(|v| v == "true" || v == "false"),
        _ => Some(valore.into()),
    };
    scelto.ok_or_else(|| ("valore_non_valido", opzione.get("nome").map_or("?".into(), |n| come_testo(n).into_owned())))
}

/// «/nome opzione:valore …» da copiare, e i nomi delle opzioni obbligatorie ancora vuote.
pub fn testo_del_comando(scheda: &Value, valori: &Value) -> Result<(String, Vec<String>), RifiutoComando> {
    let (mut testo, mut mancanti) = (format!("/{}", come_testo(&scheda["nome"])), Vec::new());
    for opzione in scheda["opzioni"].as_array().into_iter().flatten() {
        let nome = come_testo(&opzione["nome"]).into_owned();
        let scritto = &valori[nome.as_str()];
        let valore = if vuoto(scritto) { String::new() } else { valore_pulito(&come_testo(scritto)) };
        if !valore.is_empty() {
            testo += &format!(" {nome}:{}", valore_valido(opzione, &valore)?);
        } else if !vuoto(&opzione["obbligatoria"]) {
            testo += &format!(" {nome}:");
            mancanti.push(nome);
        }
    }
    if lungo(&testo) > 2000 { Err(("testo_troppo_lungo", String::new())) } else { Ok((testo, mancanti)) }
}

/// Le parole da cercare, in minuscolo.
pub fn parole(cerca: &str) -> Vec<String> {
    cerca.to_lowercase().split(testo::spazio).filter(|p| !p.is_empty()).map(Into::into).collect()
}
/// Il testo in cui si cerca: nome, percorso, descrizione, altri nomi e opzioni.
pub fn campo_del_comando(c: &Value) -> String {
    let uno = |v: &Value| if v.is_null() { String::new() } else { come_testo(v).into_owned() };
    let elenco = |v: &Value, f: &dyn Fn(&Value) -> String| v.as_array().map_or_else(Vec::new, |a| a.iter().map(f).collect());
    let mut pezzi = vec![uno(&c["nome"]), uno(&c["percorso"]), uno(&c["descrizione"]), elenco(&c["alias"], &uno).join(" ")];
    pezzi.extend(elenco(&c["opzioni"], &|o| uno(&o["nome"])));
    pezzi.join(" ").to_lowercase()
}

/// Le famiglie con i soli comandi che combaciano; quelle rimaste vuote spariscono.
pub fn cerca_comandi(famiglie: &[Value], cerca: &str, solo_utilizzabili: bool, preferiti: Option<&[String]>) -> Vec<Value> {
    let parole = parole(cerca);
    let combacia = |c: &&Value| {
        (!solo_utilizzabili || c.get("puoi").is_none_or(|p| !vuoto(p)))
            && preferiti.is_none_or(|p| c["percorso"].as_str().is_some_and(|c| p.iter().any(|p| p == c)))
            && (parole.is_empty() || {
                let campo = campo_del_comando(c);
                parole.iter().all(|p| campo.contains(p.as_str()))
            })
    };
    let ridotta = |f: &Value| {
        let tenuti: Vec<_> = f["comandi"].as_array()?.iter().filter(combacia).cloned().collect();
        let mut f = f.clone();
        (!tenuti.is_empty()).then(|| {
            f["comandi"] = tenuti.into();
            f
        })
    };
    famiglie.iter().filter_map(ridotta).collect()
}
