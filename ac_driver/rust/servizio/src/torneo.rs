//! ac_driver/rust/servizio/src/torneo.rs
//! =====================================
//! «Torneo aperto» e le azioni pericolose le decide il server, non la pipe (D210): il servizio dà una sfida monouso, il server
//! risponde con un messaggio firmato e il servizio lo accetta una volta sola. Formato e controlli puri in `iyac_analisi::torneo`.
//! Qui anche il segreto della build e la sua impronta («variante», D172).
//! Funzioni coperte: D172, D197, D210
use crate::json::{Hex, Json};
use crate::nomi::*;
use crate::win::cripto::{self, Firma, Sha256};
use crate::win::{azzera, file, filo::Blocco, sistema};
use iyac_analisi::torneo::{APRI, Atteso, Messaggio, controlla, leggi};

/// Chiave pubblica del server (X || Y). Tutta a zero: nessun torneo si apre. L'owner la genera con `strumenti/torneo_chiavi.py`;
/// la parte privata va solo nel `.env` del server.
static CHIAVE_SERVER: [u8; 64] = [0; 64];
const SFIDA_MS: u64 = 600_000;

fn configurata() -> bool {
    CHIAVE_SERVER != [0; 64]
}

/// L'impronta della build: SHA-256 delle impronte del driver installato e di questo programma.
pub fn variante() -> Option<Sha256> {
    static NOTA: Blocco<Option<Sha256>> = Blocco::nuovo(None);
    NOTA.con(|v| {
        *v = v.or_else(calcola_variante);
        *v
    })
}
pub fn calcola_variante() -> Option<Sha256> {
    let mut due = [0; 64];
    due[..32].copy_from_slice(&file::sha256(&file::driver_installato()?)?);
    due[32..].copy_from_slice(&file::sha256(&file::questo_exe()?)?);
    cripto::sha256(&due)
}

/// Firma con il segreto della build, che resta in chiaro solo per questa operazione. `None` nelle build di sviluppo.
pub fn firma_build(testo: &[u8]) -> Option<[u8; 64]> {
    if crate::manomissione::manomesso() {
        return None;
    }
    let mut s = [0; 96];
    for (s, (a, b)) in s.iter_mut().zip(crate::segreto::SEGRETO.iter().zip(&crate::segreto::MASCHERA)) {
        *s = core::hint::black_box(a ^ b);
    }
    if s == [0; 96] { None } else { cripto::firma_con(&mut s, testo) }
}

/// La sfida per il prossimo messaggio del server: vale 10 minuti e un solo tentativo.
#[derive(Default)]
pub struct Sfida(Option<([u8; 32], u64)>);
impl Sfida {
    pub fn azzera(&mut self) {
        if let Some((s, _)) = &mut self.0 {
            azzera(s);
        }
        self.0 = None;
    }
    fn consuma(&mut self) -> Option<[u8; 32]> {
        let viva = self.0.filter(|s| sistema::tick() - s.1 <= SFIDA_MS).map(|s| s.0);
        self.azzera();
        viva
    }
}

/// SHA-256 della chiave del torneo del servizio, 32 zeri se non c'è.
fn sessione(firma: Option<&Firma>) -> Sha256 {
    firma.and_then(|f| cripto::sha256(&f.pubblica)).unwrap_or_default()
}

/// `TORNEO sfida`
pub fn sfida(s: &mut Sfida, firma: Option<&Firma>, j: &mut Json) {
    let mut nuova = [0; 32];
    s.azzera();
    if !cripto::casuale(&mut nuova) {
        j.grezzo(r#"{"errore":"sfida_non_disponibile"}"#);
        return;
    }
    s.0 = Some((nuova, sistema::tick()));
    let (build, sessione) = (variante(), sessione(firma));
    j.grezzo("{");
    j.c("torneo", "sfida");
    j.c("sfida", Hex(&nuova));
    j.c("build", build.as_ref().map(|b| Hex(b)));
    j.c("sessione", Hex(&sessione));
    j.c("chiave_server", configurata());
    j.grezzo("}");
}

fn firma_valida(testo: &[u8], m: &Messaggio) -> bool {
    configurata() && cripto::firma_valida(&CHIAVE_SERVER, &testo[..m.firmata], &m.firma)
}
/// La scadenza se `testo` autorizza `azione` adesso. La sfida si consuma a ogni tentativo, riuscito o no.
pub fn autorizza(s: &mut Sfida, firma: Option<&Firma>, testo: Option<&[u8]>, azione: i32) -> Result<u64, u32> {
    let sfida = s.consuma();
    if !configurata() {
        return Err(E_CHIAVE_TORNEO);
    }
    let vale = || {
        let (testo, sfida) = (testo?, sfida?);
        let (m, build, sessione) = (leggi(testo)?, variante()?, sessione(firma));
        let atteso = Atteso {
            azione,
            torneo: crate::segreto::TORNEO,
            build: &build,
            sessione: &sessione,
            nonce: Some(&sfida),
            ora: sistema::ora_unix(),
        };
        (controlla(&m, &atteso).is_ok() && firma_valida(testo, &m)).then_some(m.scadenza)
    };
    vale().ok_or(E_NON_AUTORIZZATO)
}
/// L'apertura salvata vale ancora? Dopo un riavvio sfida e sessione di allora non ci sono più: contano firma, torneo, build e scadenza.
pub fn apertura_valida(testo: &[u8], scadenza: u64) -> bool {
    let vale = || {
        let m = leggi(testo).filter(|m| m.scadenza == scadenza)?;
        let build = variante()?;
        let atteso = Atteso {
            azione: APRI,
            torneo: crate::segreto::TORNEO,
            build: &build,
            sessione: &m.sessione,
            nonce: None,
            ora: sistema::ora_unix(),
        };
        (controlla(&m, &atteso).is_ok() && firma_valida(testo, &m)).then_some(())
    };
    vale().is_some()
}
