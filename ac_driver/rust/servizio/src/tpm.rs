//! ac_driver/rust/servizio/src/tpm.rs
//! ==================================
//! Sezione `tpm` del rapporto e comando ATTIVA. La AIK nasce con la SESSIONE e non si salva mai; il server la attiva con
//! MakeCredential, così sa che è di quel TPM. La quote copre H(nonce || H(rapporto scritto fin lì)), quindi vale solo per questo
//! rapporto, e la chiave del torneo è certificata dalla AIK (W1). Verifica il server: `core/anticheat/ac_tpm_logic.py`.
//! Funzioni coperte: D187, D205, D210
use crate::json::{Hex, Json, Valore, da_hex};
use crate::manomissione::manomesso;
use crate::win::azzera;
use crate::win::cripto::{Firma, sha256};
use crate::win::filo::Blocco;
use crate::win::tpm::{Aik, Tbs};
use alloc::vec::Vec;
use iyac_analisi::tcg::{self, EventoPcr};

const PCR_EVENTI_MAX: usize = 1024;
const CREDENZIALE_MAX: usize = 1024;

/// Passi che possono fallire (campo `errore`).
const E_FORNITORE: u32 = 1;
const E_AIK: u32 = 2;
const E_LEGAME: u32 = 3;
const E_QUOTE: u32 = 4;
const E_NONCE: u32 = 5;
/// Chiave del torneo non certificata dalla AIK.
const E_CHIAVE: u32 = 6;
const ACCESSO_NEGATO: i32 = 5;

static AIK: Blocco<Option<Aik>> = Blocco::nuovo(None);

/// Apre il fornitore e crea la chiave se mancano. In `a` il fornitore resta anche se la chiave non nasce.
fn prepara(a: &mut Option<Aik>) -> Result<(), (u32, i32)> {
    if a.as_ref().is_some_and(Aik::pronta) {
        return Ok(());
    }
    if manomesso() {
        return Err((E_AIK, ACCESSO_NEGATO)); // servizio manomesso: nessuna AIK nuova
    }
    if a.is_none() {
        *a = Some(Aik::apri().map_err(|e| (E_FORNITORE, e))?);
    }
    a.as_mut().map_or(Ok(()), |a| a.crea().map_err(|e| (E_AIK, e)))
}
pub fn chiudi() {
    AIK.con(|a| *a = None);
}

fn blob(b: Option<&Vec<u8>>) -> impl Valore {
    b.filter(|b| !b.is_empty()).map(|b| Hex(b))
}

#[derive(Default)]
struct Prove {
    ek: Option<Vec<u8>>,
    certificato: Option<Vec<u8>>,
    legame: Option<Vec<u8>>,
    quote: Option<Vec<u8>>,
    chiave: Option<Vec<u8>>,
    errore: u32,
    stato: i32,
}
impl Prove {
    /// `dati`: nonce e impronta del corpo. `corpo`: c'è un corpo da legare alla quote.
    fn raccogli(dati: Option<[u8; 64]>, corpo: bool, firma: Option<&Firma>) -> Self {
        let mut p = Self::default();
        AIK.con(|a| {
            let pronta = prepara(a);
            let Some(a) = a else {
                (p.errore, p.stato) = pronta.err().unwrap_or_default();
                return;
            };
            p.ek = a.ek();
            p.certificato = a.certificato();
            if let Err(e) = pronta {
                (p.errore, p.stato) = e;
                return;
            }
            p.legame = a.legame();
            if p.legame.is_none() {
                p.errore = E_LEGAME;
                return;
            }
            let nonce = dati.and_then(|d| d.first_chunk::<32>().copied());
            // Senza corpo (rapporto troppo grande) il nonce da solo: il server non la lega al corpo.
            let qualifica = if corpo { dati.and_then(|d| sha256(&d)) } else { nonce };
            let (Some(nonce), Some(qualifica)) = (nonce, qualifica) else {
                p.errore = E_NONCE;
                return;
            };
            match a.quote(qualifica) {
                Err(e) => (p.errore, p.stato) = (E_QUOTE, e),
                Ok(q) => {
                    p.quote = Some(q);
                    if let Some(f) = firma.filter(|f| f.tpm) {
                        p.chiave = a.certifica(f, nonce);
                        p.errore = if p.chiave.is_none() { E_CHIAVE } else { 0 };
                    }
                }
            }
        });
        p
    }
}

fn eventi(j: &mut Json, tbs: Option<&Tbs>) {
    let mut lista = alloc::vec![EventoPcr { pcr: 0, digest: [0; 32] }; PCR_EVENTI_MAX];
    let r = tbs.and_then(Tbs::registro).and_then(|l| tcg::pcr_sha256(&l, &mut lista));
    if tbs.is_some() {
        j.c("log_algoritmo", r.as_ref().map(|_| tcg::SHA256));
        j.c("log_localita", r.as_ref().map(|r| r.localita));
    }
    j.c("log_troncato", r.as_ref().is_some_and(|r| r.troncato));
    j.li("log_eventi", |j| {
        for e in &lista[..r.map_or(0, |r| r.eventi)] {
            j.og_voce(|j| {
                j.c("pcr", e.pcr);
                j.c("d", e.digest);
            });
        }
    });
}

/// `corpo`: SHA-256 del rapporto scritto finora, `None` nel rapporto ridotto.
pub fn scrivi(j: &mut Json, nonce: &[u8], corpo: Option<&[u8; 32]>, firma: Option<&Firma>) {
    let tbs = Tbs::apri();
    let info = tbs.as_ref().and_then(Tbs::info);
    let prop = tbs.as_ref().and_then(Tbs::proprieta);
    let dati = iyac_analisi::tpm::qualifica(nonce, corpo.unwrap_or(&[0; 32]));
    let p = if tbs.is_some() { Prove::raccogli(dati, corpo.is_some(), firma) } else { Prove::default() };
    j.og("tpm", |j| {
        j.c("presente", tbs.is_some());
        j.c("versione", info.as_ref().map(|i| i.versione));
        j.c("interfaccia", info.as_ref().map(|i| i.interfaccia));
        j.c("produttore", prop.as_ref().map(|p| p.produttore));
        j.c("vendor", prop.as_ref().map(|p| &p.vendor));
        j.c("firmware", prop.as_ref().and_then(|p| p.firmware));
        j.c("ek_pub", blob(p.ek.as_ref()));
        j.c("ek_certificato", blob(p.certificato.as_ref()));
        j.c("aik", blob(p.legame.as_ref()));
        j.c("dichiarazione", blob(p.quote.as_ref()));
        j.c("chiave_attestata", blob(p.chiave.as_ref()));
        j.c("errore", p.errore);
        j.c("stato", p.stato.cast_unsigned());
        eventi(j, tbs.as_ref());
    });
}

/// Nella risposta SESSIONE: la AIK nuova e l'EK pubblico, da attivare col server.
pub fn sessione(j: &mut Json) {
    let (aik, ek) = if Tbs::apri().is_some() {
        AIK.con(|a| if prepara(a).is_ok() { a.as_ref().map(|a| (a.legame(), a.ek())) } else { None }).unwrap_or_default()
    } else {
        (None, None)
    };
    j.c("aik", blob(aik.as_ref()));
    j.c("ek_pub", blob(ek.as_ref()));
}

/// `ATTIVA <credenziale esadecimale>`: rende il segreto del server. Falso: comando non valido.
pub fn attiva(a: &[u8], j: &mut Json) -> bool {
    let Some(mut credenziale) = da_hex(a, false).filter(|c| (4..=CREDENZIALE_MAX).contains(&c.len())) else { return false };
    const SENZA_CHIAVE: i32 = 0x8009_0003_u32.cast_signed(); // NTE_BAD_KEY: serve una SESSIONE prima
    let r = AIK.con(|a| a.as_ref().map_or(Err(SENZA_CHIAVE), |a| a.attiva(&credenziale)));
    azzera(&mut credenziale);
    j.grezzo("{");
    match r {
        Err(e) => {
            j.c("attiva", "errore");
            j.c("codice", e.cast_unsigned());
        }
        Ok(mut segreto) => {
            j.c("attiva", "ok");
            j.c("segreto", Hex(&segreto));
            azzera(&mut segreto);
        }
    }
    j.grezzo("}");
    true
}
