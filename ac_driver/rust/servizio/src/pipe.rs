//! ac_driver/rust/servizio/src/pipe.rs
//! ===================================
//! I comandi che il Desktop manda sulla pipe. Prima di ognuno il servizio guarda se stesso; le azioni pericolose a torneo aperto
//! vogliono il messaggio firmato dal server in coda al comando (D210). Chi può collegarsi lo decide `win::pipe`.
//! Funzioni coperte: D165, D188, D197, D205, D210, D235
use crate::avvio::{self, Riavvio};
use crate::contesto::Contesto;
use crate::json::Json;
use crate::nomi::*;
use crate::sessione::{self, nonce_valido};
use crate::win::pipe::{Fine, Pipe};
use crate::win::sistema::{sessione_console, tick};
use crate::{input, manomissione, overlay, pcie, pezzi, pulizia, rapporto, torneo, tpm};
use iyac_analisi::torneo::{APRI, CHIUDI, FINE, GIOCO_0, INTESTAZIONE, PULIZIA, RIAVVIO, SONDE_SPEGNI};

/// Il comando e il messaggio firmato dopo «a capo IYAC-TORNEO 1 a capo». Solo per i comandi che lo possono portare.
fn separa(r: &[u8]) -> (&[u8], Option<&[u8]>) {
    let ammessi: [&[u8]; 6] = [b"AVVIO ", b"RIAVVIO ", b"SONDE ", b"GIOCO ", b"PULIZIA ", b"FINE"];
    let segno = [b"\n", INTESTAZIONE, b"\n"].concat();
    if ammessi.iter().any(|a| r.starts_with(a))
        && let Some(i) = r.windows(segno.len()).position(|w| w == segno)
    {
        return (&r[..i], Some(&r[i + 1..]));
    }
    (r, None)
}
fn numero(t: &[u8], cifre: core::ops::RangeInclusive<usize>) -> Option<u32> {
    (cifre.contains(&t.len()) && t.iter().all(u8::is_ascii_digit)).then(|| core::str::from_utf8(t).ok()?.parse().ok())?
}

fn esito(j: &mut Json, cosa: &str, ok: bool) {
    j.grezzo("{");
    j.c(cosa, if ok { "ok" } else { "rifiutato" });
    j.grezzo("}");
}
fn rifiuto(j: &mut Json, cosa: &str, codice: u32) {
    j.grezzo("{");
    j.c(cosa, "rifiutato");
    j.c("codice", codice);
    j.grezzo("}");
}
fn non_autorizzato(j: &mut Json, codice: u32) {
    j.grezzo(if codice == E_CHIAVE_TORNEO { r#"{"errore":"chiave_server_assente"}"# } else { r#"{"errore":"non_autorizzato"}"# });
}
/// Risposta di AVVIO e RIAVVIO: esito, codice d'errore e copertura.
fn con_copertura(j: &mut Json, cosa: &str, r: Result<(), u32>) {
    j.grezzo("{");
    j.c(cosa, if r.is_ok() { "ok" } else { "errore" });
    j.c("codice", r.err().unwrap_or(0));
    j.c("copertura", avvio::copertura());
    j.grezzo("}");
}

impl Contesto {
    fn autorizza(&mut self, firmato: Option<&[u8]>, azione: i32) -> Result<u64, u32> {
        torneo::autorizza(&mut self.sfida, self.firma.as_ref(), firmato, azione)
    }
    fn stato(&self, j: &mut Json) {
        let da = tick() - self.inizio;
        j.grezzo("{");
        j.c("stato", "attivo");
        j.c("driver_abi", avvio::versione()[3]);
        j.c("secondi_attivo", da / 1000);
        j.c("secondi_rimasti", SESSIONE_MAX_MS.saturating_sub(da) / 1000);
        j.c("elenco", self.elenco.stato.nome());
        j.c("firma_tpm", self.firma.as_ref().is_some_and(|f| f.tpm));
        j.c("copertura", avvio::copertura());
        j.grezzo("}");
    }
    fn rapporto(&self, nonce: &[u8], j: &mut Json) {
        let Some(firma) = &self.firma else {
            j.grezzo(r#"{"errore":"firma_non_disponibile"}"#);
            return;
        };
        let r = rapporto::costruisci(&self.elenco, nonce, Some(firma), RAPPORTO_MAX - 1024);
        match firma.firma(r.testo()) {
            None => j.grezzo(r#"{"errore":"firma_fallita"}"#),
            Some(f) => {
                j.grezzo(r.testo());
                manomissione::coda_firmata(j, firma, &f);
            }
        }
    }
    fn riavvio(&mut self, come: &[u8], firmato: Option<&[u8]>, sessione: u32, j: &mut Json) -> bool {
        let modo = match come {
            b"ora" => Some(Riavvio::Ora),
            b"attesa" => Some(Riavvio::Attesa),
            b"forzato" => Some(Riavvio::Forzato),
            b"rimanda" => Some(Riavvio::Rimanda(avvio::ATTESA_S)),
            _ => come
                .strip_prefix(b"rimanda ")
                .and_then(|n| numero(n, 2..=4))
                .filter(|n| (30..=300).contains(n))
                .map(Riavvio::Rimanda),
        };
        // Un altro utente non riavvia il PC: chi chiede deve sedere davanti, e serve il sì del server per questa sessione.
        let ammesso =
            if sessione_console() == Some(sessione) { self.autorizza(firmato, RIAVVIO).map(|_| ()) } else { Err(E_NON_CONSOLE) };
        let r = match (ammesso, modo) {
            (Ok(()), None) => return false,
            (Ok(()), Some(modo)) => avvio::riavvia(&modo),
            (Err(e), _) => Err(e),
        };
        con_copertura(j, "riavvio", r);
        true
    }

    /// Prepara la risposta in `j`. Falso se il comando non è valido.
    fn gestisci(&mut self, intera: &[u8], sessione: u32, j: &mut Json) -> bool {
        let (r, firmato) = separa(intera);
        let aperto = avvio::torneo_aperto();
        // I comandi che usano la chiave di sessione, la AIK o il segreto della build: con il servizio manomesso ricevono l'avviso.
        let con_segreti = [&b"SESSIONE "[..], b"ATTIVA ", b"DOMANDA ", b"RAPPORTO "].iter().any(|p| r.starts_with(p));
        let nonce = r.strip_prefix(b"RAPPORTO ").filter(|n| nonce_valido(n));
        if manomissione::controlla(self, con_segreti, nonce) && con_segreti {
            j.grezzo(self.avviso.as_deref().unwrap_or(manomissione::GENERICO));
            self.finito = true;
            return true;
        }
        let (nome, a) = r.split_at(r.iter().position(|&c| matches!(c, b' ' | b'\n')).map_or(r.len(), |i| i + 1));
        match (nome, a) {
            (b"STATO", _) => self.stato(j),
            (b"TORNEO ", b"sfida") => torneo::sfida(&mut self.sfida, self.firma.as_ref(), j),
            (b"AVVIO ", b"apri" | b"chiudi") => {
                let apri = a == b"apri";
                let r = self.autorizza(firmato, if apri { APRI } else { CHIUDI }).and_then(|scadenza| {
                    if apri {
                        avvio::apri(firmato.unwrap_or_default(), scadenza)?
                    } else {
                        avvio::chiudi()?
                    }
                    pcie::sonde(apri);
                    Ok(())
                });
                con_copertura(j, "avvio", r);
            }
            (b"RIAVVIO ", _) => return self.riavvio(a, firmato, sessione, j),
            (b"GIOCO ", _) => {
                let Some(pid) = numero(a, 1..=10).filter(|&p| p <= 0x3FFF_FFFF) else { return false };
                if pid == 0
                    && aperto
                    && let Err(e) = self.autorizza(firmato, GIOCO_0)
                {
                    rifiuto(j, "gioco", e);
                    return true;
                }
                overlay::imposta_gioco(pid);
                esito(j, "gioco", true);
            }
            (b"SONDE ", b"accendi" | b"spegni") => {
                let accendi = a == b"accendi";
                if !accendi
                    && aperto
                    && let Err(e) = self.autorizza(firmato, SONDE_SPEGNI)
                {
                    rifiuto(j, "sonde", e);
                    return true;
                }
                let ok = pcie::sonde(accendi);
                j.grezzo("{");
                j.c("sonde", if ok { "ok" } else { "rifiutato" });
                j.c("accese", pcie::sonde_accese());
                j.grezzo("}");
            }
            (b"SESSIONE ", _) => return sessione::apri(self, a, j),
            (b"DOMANDA ", _) => return sessione::domanda(a, j),
            (b"ATTIVA ", _) => return tpm::attiva(a, j),
            (b"INPUT ", _) if a.len() == iyac_analisi::movimento::RISULTATO_BYTE => esito(j, "input", input::dal_desktop(a)),
            (b"SCHERMI ", _) if a.len() == iyac_analisi::pezzi::SCHERMI_BYTE => esito(j, "schermi", pezzi::dal_desktop(a)),
            (b"OVERLAY ", _) if a.len() == iyac_analisi::overlay::AIUTANTE_BYTE => esito(j, "overlay", overlay::dal_desktop(a)),
            (b"RAPPORTO ", _) => match nonce {
                Some(n) => self.rapporto(n, j),
                None => return false,
            },
            (b"ELENCO\n", _) => {
                let stato = self.elenco.carica(a);
                j.grezzo("{");
                j.c("elenco", stato.nome());
                j.grezzo("}");
            }
            (b"PULIZIA ", _) if a.len() >= 64 => {
                if aperto && let Err(e) = self.autorizza(firmato, PULIZIA) {
                    non_autorizzato(j, e);
                    return true;
                }
                return pulizia::esegui(self, a, j);
            }
            (b"FINE", b"") => {
                if aperto && let Err(e) = self.autorizza(firmato, FINE) {
                    non_autorizzato(j, e);
                    return true;
                }
                self.finito = true;
                j.grezzo("OK");
            }
            _ => return false,
        }
        true
    }

    /// Quanto manca alla fine della sessione o al limite senza richieste.
    fn resta(&self) -> u32 {
        let fine = (self.inizio + SESSIONE_MAX_MS).min(self.ultima + FERMO_MAX_MS);
        u32::try_from(fine.saturating_sub(tick())).unwrap_or(u32::MAX - 1)
    }
}

/// Serve i client uno alla volta finché non arriva lo stop, FINE, la scadenza o un errore. 0 = fine normale.
pub fn servi(c: &mut Contesto) -> u32 {
    let mut pipe = match Pipe::nuova(PIPE, RICHIESTA_MAX) {
        Ok(p) => p,
        Err(e) => return e, // nome già di qualcun altro: nel dubbio non si serve
    };
    while !c.finito {
        match c.resta() {
            0 => break,
            ms => match pipe.aspetta(ms) {
                Ok(()) => {}
                Err(Fine::Riprova) => continue,
                Err(Fine::Basta) => break,
            },
        }
        let servito = pipe.servi(CHIAVE, DESKTOP_EXE, |richiesta: &[u8], sessione| {
            let mut j = Json::nuovo(RAPPORTO_MAX);
            if c.gestisci(richiesta, sessione, &mut j) {
                c.ultima = tick();
            } else {
                j.svuota();
                j.grezzo(r#"{"errore":"comando_non_valido"}"#);
            }
            j
        });
        if let Err(e) = servito {
            return e; // senza un'altra istanza pronta non si continua
        }
    }
    0
}
