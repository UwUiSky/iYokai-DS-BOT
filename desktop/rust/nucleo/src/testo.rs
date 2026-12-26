//! desktop/rust/nucleo/src/testo.rs
//! ================================
//! Piccoli lavori sui testi e sui valori JSON, con le stesse regole del Python: spazi, tagli per caratteri, numeri scritti.
//! Funzioni coperte: D237, #189

use std::borrow::Cow;

use serde_json::Value;

/// Mette in fila numeri little endian, come `struct.pack("<...")`.
pub(crate) fn numeri(uscita: &mut Vec<u8>, valori: &[u32]) {
    valori.iter().for_each(|v| uscita.extend_from_slice(&v.to_le_bytes()));
}

/// I primi `n` caratteri.
pub fn primi(testo: &str, n: usize) -> &str {
    testo.char_indices().nth(n).map_or(testo, |(i, _)| &testo[..i])
}
pub fn lungo(testo: &str) -> usize {
    testo.chars().count()
}

/// Gli spazi come li intende Python: anche i quattro separatori ASCII.
pub fn spazio(c: char) -> bool {
    c.is_whitespace() || ('\x1c'..='\x1f').contains(&c)
}
pub fn pulito(testo: &str) -> &str {
    testo.trim_matches(spazio)
}
/// Su una riga sola, con spazi singoli.
pub fn una_riga(testo: &str) -> String {
    testo.split(spazio).filter(|p| !p.is_empty()).collect::<Vec<_>>().join(" ")
}
/// Lettere e cifre di ogni alfabeto, e il trattino basso.
pub fn di_parola(c: char) -> bool {
    c.is_alphanumeric() || c == '_'
}

/// Un numero con la virgola come lo scrive Python: `5.0`, `1e+16`, `1e-05`.
pub fn con_virgola(n: f64) -> String {
    let e = if n == 0.0 { 0 } else { format!("{n:e}").split_once('e').and_then(|(_, e)| e.parse::<i32>().ok()).unwrap_or(0) };
    if !n.is_finite() || (-4..16).contains(&e) {
        return format!("{n:?}");
    }
    let testo = format!("{n:e}");
    let base = testo.split_once('e').map_or("", |t| t.0);
    format!("{base}e{}{:02}", if e < 0 { '-' } else { '+' }, e.abs())
}

/// Arrotonda alla cifra decimale `cifre` come `round()` di Python.
pub fn arrotonda(n: f64, cifre: usize) -> f64 {
    format!("{n:.cifre$}").parse().unwrap_or(n)
}

/// `str(valore)`: per i dati che dovrebbero essere testi e a volte non lo sono.
pub fn come_testo(v: &Value) -> Cow<'_, str> {
    match v {
        Value::String(s) => s.as_str().into(),
        Value::Null => "None".into(),
        Value::Bool(true) => "True".into(),
        Value::Bool(false) => "False".into(),
        Value::Number(n) if n.is_f64() => con_virgola(n.as_f64().unwrap_or_default()).into(),
        altro => altro.to_string().into(),
    }
}
/// Vuoto, zero o assente: ciò che per Python è «falso».
pub fn vuoto(v: &Value) -> bool {
    match v {
        Value::Null | Value::Bool(false) => true,
        Value::Bool(true) => false,
        Value::Number(n) => n.as_f64() == Some(0.0),
        Value::String(s) => s.is_empty(),
        Value::Array(a) => a.is_empty(),
        Value::Object(o) => o.is_empty(),
    }
}

const GIORNO: i64 = 86_400;

/// Una data ISO 8601 (`2026-12-26T19:00:00+00:00`, con o senza ora, decimi e fuso) in microsecondi dal 1970. Senza fuso è UTC.
pub fn data_iso(testo: &str) -> Option<i64> {
    let cifre =
        |s: &str, n: usize| (s.len() == n && s.bytes().all(|c| c.is_ascii_digit())).then(|| s.parse::<i64>().ok()).flatten();
    let (a, m, g) = (cifre(testo.get(..4)?, 4)?, cifre(testo.get(5..7)?, 2)?, cifre(testo.get(8..10)?, 2)?);
    let bisestile = a % 4 == 0 && (a % 100 != 0 || a % 400 == 0);
    let giorni = [31, if bisestile { 29 } else { 28 }, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    let del_mese = *giorni.get(usize::try_from(m - 1).ok()?)?;
    if testo.get(4..5)? != "-" || testo.get(7..8)? != "-" || a == 0 || !(1..=del_mese).contains(&g) {
        return None;
    }
    // Giorni dal 1970 col calendario che parte a marzo: febbraio, il mese strano, è l'ultimo.
    let (anno, mese) = if m > 2 { (a, m - 3) } else { (a - 1, m + 9) };
    let giorno = 365 * anno + anno / 4 - anno / 100 + anno / 400 + (153 * mese + 2) / 5 + g - 1 - 719_468;
    let Some(resto) = testo.get(10..).filter(|r| !r.is_empty()) else { return Some(giorno * GIORNO * 1_000_000) };
    let resto = resto.strip_prefix(['T', ' '])?;
    let (orario, fuso) = resto.split_at(resto.find(['+', '-', 'Z', 'z']).unwrap_or(resto.len()));
    let (secondi, micro) = ora(orario)?;
    let differenza = match fuso {
        "" | "Z" | "z" => 0,
        f => {
            let (s, _) = ora(&f[1..]).filter(|o| o.1 == 0)?;
            if f.starts_with('-') { -s } else { s }
        }
    };
    Some((giorno * GIORNO + secondi - differenza) * 1_000_000 + micro)
}

/// `HH:MM[:SS[.decimi]]` in secondi e microsecondi.
fn ora(testo: &str) -> Option<(i64, i64)> {
    let (intero, decimi) = testo.split_once('.').map_or((testo, ""), |(i, d)| (i, d));
    let mut parti = intero
        .split(':')
        .map(|p| (p.len() == 2 && p.bytes().all(|c| c.is_ascii_digit())).then(|| p.parse::<i64>().ok()).flatten());
    let (h, m) = (parti.next()??, parti.next()??);
    let s = match parti.next() {
        Some(s) => s?,
        None if decimi.is_empty() && !testo.ends_with('.') => 0,
        None => return None,
    };
    let giusti = parti.next().is_none()
        && h < 24
        && m < 60
        && s < 60
        && decimi.bytes().all(|c| c.is_ascii_digit())
        && !testo.ends_with('.');
    let micro = format!("{:0<6}", primi(decimi, 6)).parse().ok()?;
    giusti.then_some((h * 3600 + m * 60 + s, micro))
}
