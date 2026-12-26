//! desktop/rust/nucleo/src/notifiche.rs
//! ====================================
//! Avvisi del servizio: quale link si può aprire e di quale canale parla un avviso. Il programma apre solo messaggi di Discord.
//! Funzioni coperte: D.5, D.6

use std::sync::LazyLock;

use regex_lite::Regex;

static MESSAGGIO: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^https://discord\.com/channels/(\d{1,20}|@me)/\d{1,20}/\d{1,20}$").expect("scritta qui"));
static STREAMER: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"https://(?:www\.)?(twitch\.tv|kick\.com)/([A-Za-z0-9_\-]+)").expect("scritta qui"));

pub fn link_valido(link: &str) -> bool {
    MESSAGGIO.is_match(link)
}

/// Piattaforma e canale dal link nel testo di un avviso `streamer`. Un link più lungo del solo canale non è nostro.
pub fn canale(testo: &str) -> Option<(&'static str, String)> {
    STREAMER.captures_iter(testo).find_map(|c| {
        let (sito, nome) = (c.get(1)?, c.get(2)?);
        let dopo = testo[nome.end()..].chars().next();
        let solo = nome.len() <= 50 && !dopo.is_some_and(|c| crate::testo::di_parola(c) || c == '/');
        solo.then(|| (if sito.as_str() == "twitch.tv" { "twitch" } else { "kick" }, nome.as_str().to_lowercase()))
    })
}
