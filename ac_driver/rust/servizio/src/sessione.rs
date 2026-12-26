//! ac_driver/rust/servizio/src/sessione.rs
//! =======================================
//! SESSIONE (D197): nasce la chiave del torneo e il servizio firma la sfida del server con il segreto della build; il server
//! registra la chiave solo se quella firma è della build data a QUEL giocatore per QUEL torneo. Con lei nasce la AIK del TPM (D205).
//! DOMANDA (D187): le domande a sorpresa del server, firmate con lo stesso segreto.
//! Funzioni coperte: #179, D187, D197, D205
use crate::contesto::Contesto;
use crate::json::{Hex, Json, hex};
use crate::nomi::*;
use crate::segreto::TORNEO;
use crate::win::cripto::{Firma, Sha256};
use crate::{manomissione, torneo, tpm};
use alloc::string::String;

/// 64 cifre esadecimali minuscole.
pub fn nonce_valido(t: &[u8]) -> bool {
    t.len() == 64 && t.iter().all(|c| matches!(c, b'0'..=b'9' | b'a'..=b'f'))
}
/// `<torneo> <sfida>`, niente altro.
fn argomenti(a: &[u8]) -> Option<(u64, &str)> {
    let (numero, sfida) = core::str::from_utf8(a).ok()?.split_once(' ')?;
    let valido = (1..=20).contains(&numero.len()) && !numero.starts_with('0') && numero.bytes().all(|c| c.is_ascii_digit());
    // Un numero oltre i 64 bit non è di nessun torneo.
    (valido && nonce_valido(sfida.as_bytes())).then(|| (numero.parse().unwrap_or(u64::MAX), sfida))
}
fn esa(b: &[u8]) -> String {
    hex(b).into_iter().map(char::from).collect()
}
fn errore(j: &mut Json, cosa: &str, codice: u32) {
    j.grezzo("{");
    j.c(cosa, "errore");
    j.c("codice", codice);
    j.grezzo("}");
}
fn giusto(torneo: u64) -> Result<(), u32> {
    match TORNEO {
        0 => Err(E_SENZA_SEGRETO),
        t if t != torneo => Err(E_TORNEO_DIVERSO),
        _ => Ok(()),
    }
}

struct Nuova {
    firma: Firma,
    build: Sha256,
    firma_build: [u8; 64],
}
fn nuova(n: u64, sfida: &str) -> Result<Nuova, u32> {
    if manomissione::manomesso() {
        return Err(E_MANOMESSO);
    }
    let firma = Firma::nuova().ok_or_else(|| crate::win::errore().max(1))?;
    let build = torneo::calcola_variante().ok_or(1359u32)?; // ERROR_INTERNAL_ERROR
    let testo = scritto!("IYAC-SESSIONE 1\n{n}\n{sfida}\n{}\n{}\n{}", esa(&firma.pubblica), firma.fornitore(), esa(&build));
    let firma_build = torneo::firma_build(testo.as_bytes()).ok_or(E_SENZA_SEGRETO)?;
    Ok(Nuova { firma, build, firma_build })
}

/// Falso: comando non valido.
pub fn apri(c: &mut Contesto, a: &[u8], j: &mut Json) -> bool {
    let Some((n, sfida)) = argomenti(a) else { return false };
    let r = giusto(n).and_then(|()| {
        // Una chiave nuova a ogni SESSIONE: quella di prima muore qui, e anche la sua AIK.
        c.firma = None;
        tpm::chiudi();
        nuova(n, sfida)
    });
    match r {
        Err(e) => errore(j, "sessione", e),
        Ok(s) => {
            j.grezzo("{");
            j.c("sessione", "ok");
            j.c("chiave", Hex(&s.firma.pubblica));
            j.c("fornitore", s.firma.fornitore());
            j.c("build", Hex(&s.build));
            j.c("firma_build", Hex(&s.firma_build));
            tpm::sessione(j); // AIK ed EK: il server risponde con la credenziale per ATTIVA
            j.grezzo("}");
            c.firma = Some(s.firma);
        }
    }
    true
}

pub fn domanda(a: &[u8], j: &mut Json) -> bool {
    let Some((n, sfida)) = argomenti(a) else { return false };
    let risposta = || {
        giusto(n)?;
        let build = torneo::calcola_variante().ok_or(E_TORNEO_DIVERSO)?;
        torneo::firma_build(scritto!("IYAC-DOMANDA 1\n{n}\n{sfida}\n{}", esa(&build)).as_bytes()).ok_or(E_SENZA_SEGRETO)
    };
    match risposta() {
        Err(e) => errore(j, "domanda", e),
        Ok(firma) => {
            j.grezzo("{");
            j.c("domanda", "ok");
            j.c("firma", Hex(&firma));
            j.grezzo("}");
        }
    }
    true
}
