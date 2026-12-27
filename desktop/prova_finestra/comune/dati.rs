//! desktop/prova_finestra/comune/dati.rs
//! =====================================
//! I dati finti e i testi veri usati dai due prototipi della finestra: 300 avvisi e le 10 lingue di iYokai Desktop.
//! Funzioni coperte: D237 (#189)

use serde_json::Value;

pub const PAGINE: [&str; 11] =
    ["home", "avvisi", "streamer", "clip", "tornei", "comandi", "wiki", "stato", "strumenti", "dispositivi", "impostazioni"];
pub const TIPI: [&str; 8] = ["menzione", "risposta", "parola", "promemoria", "assistenza", "staff", "streamer", "giveaway"];

macro_rules! lingue {
    ($($c:literal),*) => { &[$(($c, include_str!(concat!("../../iyokai_desktop/lingue/", $c, ".json")))),*] };
}
pub const LINGUE: &[(&str, &str)] = lingue!("it", "en-US", "ja", "de", "es-ES", "fr", "ko", "ru", "uk", "zh-CN");

pub struct Testi(Value);

impl Testi {
    pub fn nuovi(lingua: &str) -> Self {
        let testo = LINGUE.iter().find(|(c, _)| *c == lingua).unwrap_or(&LINGUE[0]).1;
        Self(serde_json::from_str(testo).unwrap_or(Value::Null))
    }

    pub fn t(&self, chiave: &str) -> String {
        self.0[chiave].as_str().unwrap_or(chiave).to_owned()
    }

    pub fn titolo(&self, a: &Avviso) -> String {
        self.t(&format!("avviso_{}", a.tipo)).replace("{autore}", &a.autore).replace("{canale}", &a.canale)
    }
}

#[derive(Clone)]
pub struct Avviso {
    pub id: i64,
    pub tipo: String,
    pub autore: String,
    pub canale: String,
    pub quando: String,
    pub testo: String,
    pub letto: bool,
}

pub fn avvisi() -> Vec<Avviso> {
    let v: Vec<Value> = serde_json::from_str(include_str!("avvisi.json")).unwrap_or_default();
    let s = |v: &Value, k: &str| v[k].as_str().unwrap_or_default().to_owned();
    v.iter()
        .map(|v| Avviso {
            id: v["id"].as_i64().unwrap_or(0),
            tipo: s(v, "tipo"),
            autore: s(v, "autore"),
            canale: s(v, "canale"),
            quando: s(v, "quando"),
            testo: s(v, "testo"),
            letto: v["letto"].as_bool().unwrap_or(false),
        })
        .collect()
}

/// L'indirizzo del lettore si dice con `--lettore URL`: nelle misure è una pagina locale, dal vivo un canale vero.
pub fn argomento(nome: &str) -> Option<String> {
    let mut a = std::env::args();
    a.find(|x| x == nome).and_then(|_| a.next())
}
