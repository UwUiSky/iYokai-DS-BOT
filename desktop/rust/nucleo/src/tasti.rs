//! desktop/rust/nucleo/src/tasti.rs
//! ================================
//! I tasti rapidi scritti dalla persona («Ctrl+Alt+T»), tradotti nei numeri di Windows.
//! Funzioni coperte: SPEC D.5

use crate::Errore;

const NON_VALIDO: Errore = Errore("tasto_non_valido");
const ALT: u32 = 1;
const CTRL: u32 = 2;
const MAIUSC: u32 = 4;
const WIN: u32 = 8;

fn modificatore(nome: &str) -> Option<u32> {
    Some(match nome.to_ascii_lowercase().as_str() {
        "ctrl" | "control" => CTRL,
        "alt" => ALT,
        "shift" => MAIUSC,
        "meta" | "win" => WIN,
        _ => return None,
    })
}

/// Da 1 a 24 per i tasti F1-F24.
fn tasto_f(tasto: &str) -> Option<u32> {
    let n = tasto.strip_prefix(['F', 'f'])?;
    let pulito = !n.starts_with('0') && n.bytes().all(|c| c.is_ascii_digit());
    n.parse().ok().filter(|n| pulito && (1..=24).contains(n))
}

/// Modificatori e codice del tasto. Serve almeno Ctrl, Alt o Win; con `f_da_solo` vale anche un tasto F da solo o col Maiusc.
pub fn analizza(testo: &str, f_da_solo: bool) -> Result<(u32, u32), Errore> {
    let mut parti: Vec<&str> = testo.split('+').map(str::trim).collect();
    let tasto = parti.pop().filter(|t| !t.is_empty()).ok_or(NON_VALIDO)?;
    let mut mods = 0;
    for m in parti {
        let m = modificatore(m).filter(|m| mods & m == 0).ok_or(NON_VALIDO)?;
        mods |= m;
    }
    let f = tasto_f(tasto);
    if mods & (CTRL | ALT | WIN) == 0 && !(f_da_solo && f.is_some()) {
        return Err(NON_VALIDO);
    }
    let codice = match tasto.as_bytes() {
        [c] if c.is_ascii_alphanumeric() => Some(c.to_ascii_uppercase().into()),
        _ if tasto.eq_ignore_ascii_case("space") => Some(0x20),
        _ => f.map(|n| 0x6F + n),
    };
    Ok((mods, codice.ok_or(NON_VALIDO)?))
}
