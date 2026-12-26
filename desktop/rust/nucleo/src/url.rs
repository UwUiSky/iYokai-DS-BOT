//! desktop/rust/nucleo/src/url.rs
//! ==============================
//! Gli indirizzi web letti con severità: spazi, controlli, barre rovesciate e utenti (`chi@sito`) non si accettano mai, perché i browser
//! li leggono in modi diversi e da lì passano gli inganni.
//! Funzioni coperte: D237, #189

pub struct Url<'a> {
    pub schema: String,
    /// Sito e porta, com'è scritto.
    pub sito: &'a str,
    pub percorso: &'a str,
    pub domanda: &'a str,
    pub frammento: &'a str,
}

/// Solo `schema://sito...`.
pub fn leggi(testo: &str) -> Option<Url<'_>> {
    if testo.contains(|c: char| c <= ' ' || c == '\x7f' || c == '\\') {
        return None;
    }
    let (schema, resto) = testo.split_once("://")?;
    let schema_giusto = schema.starts_with(|c: char| c.is_ascii_alphabetic())
        && schema.bytes().all(|c| c.is_ascii_alphanumeric() || b"+-.".contains(&c));
    let (sito, resto) = resto.split_at(resto.find(['/', '?', '#']).unwrap_or(resto.len()));
    // Le quadre servono solo a chiudere un indirizzo IPv6.
    let parentesi = !sito.contains(['[', ']']) || (sito.starts_with('[') && sito.contains(']'));
    if !schema_giusto || sito.is_empty() || sito.contains('@') || !parentesi {
        return None;
    }
    let (resto, frammento) = resto.split_once('#').unwrap_or((resto, ""));
    let (percorso, domanda) = resto.split_once('?').unwrap_or((resto, ""));
    Some(Url { schema: schema.to_ascii_lowercase(), sito, percorso, domanda, frammento })
}

impl Url<'_> {
    /// Il sito senza porta, in minuscolo. Vuoto se la forma è strana.
    pub fn host(&self) -> String {
        let nome = if self.sito.starts_with('[') {
            self.sito.split_inclusive(']').next().unwrap_or_default()
        } else {
            self.sito.split(':').next().unwrap_or_default()
        };
        nome.to_lowercase()
    }
    pub fn https(&self) -> bool {
        self.schema == "https" && !self.host().is_empty()
    }
}

/// `%2e` torna `.`: serve a trovare i «..» nascosti.
pub fn senza_percento(testo: &str) -> String {
    let (b, mut fuori, mut i) = (testo.as_bytes(), Vec::new(), 0);
    while i < b.len() {
        let cifre = b.get(i + 1..i + 3).filter(|c| b[i] == b'%' && c.iter().all(u8::is_ascii_hexdigit));
        match cifre.and_then(|c| u8::from_str_radix(std::str::from_utf8(c).ok()?, 16).ok()) {
            Some(c) => {
                fuori.push(c);
                i += 3
            }
            None => {
                fuori.push(b[i]);
                i += 1
            }
        }
    }
    String::from_utf8_lossy(&fuori).into_owned()
}

/// Un valore da mettere dopo il `?`, come `quote_plus`.
pub fn con_percento(testo: &str) -> String {
    let scrivi = |c: u8| match c {
        b' ' => "+".into(),
        c if c.is_ascii_alphanumeric() || b"_.-~".contains(&c) => (c as char).to_string(),
        c => format!("%{c:02X}"),
    };
    testo.bytes().map(scrivi).collect()
}
