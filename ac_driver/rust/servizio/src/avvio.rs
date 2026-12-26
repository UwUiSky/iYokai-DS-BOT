//! ac_driver/rust/servizio/src/avvio.rs
//! ====================================
//! Il driver parte con Windows solo finché un torneo è aperto: StartType 1 all'apertura, 3 alla chiusura. «Aperto» vale solo con il
//! messaggio firmato dal server, salvato nel registro e ricontrollato a ogni lettura (D210). Il riavvio ha sempre un avviso, e non
//! si fa se il driver è già partito con Windows; a T-5 è forzato (D197).
//! Funzioni coperte: D188, D197, D210
use crate::json::{Json, Og, Valore};
use crate::nomi::*;
use crate::torneo;
use crate::win::protocollo::{ABI, AvvioOut, VersioneOut};
use crate::win::{driver, errore, file, filo::Blocco, filo::dormi, registro, sc, sistema};
use alloc::vec::Vec;
use core::sync::atomic::{AtomicBool, Ordering};

const TORNEO_MAX_S: u64 = 72 * 3600;
const TESTO_MAX: usize = iyac_analisi::torneo::TESTO_MAX;
/// Dopo la scadenza del conto si aspetta ancora un po', poi si guarda se qualcuno ha annullato il riavvio.
const MARGINE_MS: u64 = 20_000;
const RIPROGRAMMA_MAX: u32 = 3;
const FORZATO_S: u32 = 60;
pub const ATTESA_S: u32 = 300;

/// Dopo la pulizia la nostra chiave di registro non si ricrea.
static PULITO: AtomicBool = AtomicBool::new(false);
fn chiave() -> Option<registro::Chiave> {
    if PULITO.load(Ordering::Acquire) { None } else { registro::crea(CHIAVE) }
}
fn numero(nome: &[u16]) -> Option<u32> {
    registro::leggi_numero(CHIAVE, nome, 0)
}

/// Versione del driver (tre numeri) e del suo contratto, zero finché non risponde.
static VERSIONE: Blocco<[u32; 4]> = Blocco::nuovo([0; 4]);
pub fn versione() -> [u32; 4] {
    VERSIONE.con(|v| *v)
}

/// Avvia il driver, apre il canale e controlla che parli la nostra versione.
pub fn driver_avvia() -> bool {
    if !cfg!(feature = "finto") && !sc::avvia(DRIVER) {
        return false;
    }
    let aperto = (0..20).any(|_| {
        driver::apri() || {
            dormi(150);
            false
        }
    });
    if aperto && let Some(v) = driver::leggi::<VersioneOut>().filter(|v| v.abi == ABI) {
        VERSIONE.con(|x| *x = [v.maggiore, v.minore, v.correzione, v.abi]);
        return true;
    }
    driver_ferma();
    false
}
/// Chiude il canale. Con un torneo aperto il driver resta caricato, altrimenti si scarica: niente resta in memoria.
pub fn driver_ferma() {
    driver::chiudi();
    if sc::tipo_avvio(DRIVER) != Some(sc::AVVIO_SISTEMA) {
        sc::ferma(DRIVER);
    }
}

/// L'ultima apertura controllata: la firma si rifà solo se il testo salvato cambia.
struct Apertura {
    testo: Vec<u8>,
    scadenza: u32,
    valida: bool,
}
static APERTURA: Blocco<Option<Apertura>> = Blocco::nuovo(None);

pub fn torneo_aperto() -> bool {
    if numero(TORNEO_APERTO) != Some(1) {
        return false;
    }
    let Some(scadenza) = numero(TORNEO_SCADENZA).filter(|&s| sistema::ora_unix() <= u64::from(s)) else {
        let _ = chiudi(); // scaduto o senza scadenza: si chiude da solo
        return false;
    };
    let mut b = [0; TESTO_MAX];
    let Some(n) = registro::leggi_binario(CHIAVE, TORNEO_FIRMATO, &mut b).filter(|&n| n != 0) else { return false };
    let testo = &b[..n];
    APERTURA.con(|a| match a {
        Some(a) if a.testo == testo && a.scadenza == scadenza => a.valida,
        _ => {
            let valida = torneo::apertura_valida(testo, scadenza.into());
            *a = Some(Apertura { testo: testo.to_vec(), scadenza, valida });
            valida
        }
    })
}

/// Apre con il messaggio del server (già controllato) e la sua scadenza.
pub fn apri(firmato: &[u8], scadenza: u64) -> Result<(), u32> {
    let limite = sistema::ora_unix() + TORNEO_MAX_S + iyac_analisi::torneo::ANTICIPO_S;
    if firmato.is_empty() || firmato.len() > TESTO_MAX || scadenza == 0 || scadenza > limite {
        return Err(87); // ERROR_INVALID_PARAMETER
    }
    // Il caricatore di avvio cerca il driver solo in System32\drivers.
    if !file::driver_installato().is_some_and(|p| file::attributi(&p).is_some()) {
        return Err(2); // ERROR_FILE_NOT_FOUND
    }
    if !sc::imposta_avvio(DRIVER, sc::AVVIO_SISTEMA) {
        return Err(errore());
    }
    // Prima il messaggio e la scadenza, poi il segno: un'apertura a metà non vale.
    if let Some(k) = chiave() {
        k.scrivi_binario(TORNEO_FIRMATO, firmato);
        k.scrivi_numero(TORNEO_SCADENZA, u32::try_from(scadenza).unwrap_or(u32::MAX));
        k.scrivi_numero(TORNEO_APERTO, 1);
    }
    Ok(())
}
/// Il driver torna su richiesta. I rinvii usati restano: chiudere e riaprire non ne regala un altro.
pub fn chiudi() -> Result<(), u32> {
    if !sc::imposta_avvio(DRIVER, sc::AVVIO_RICHIESTA) {
        return Err(errore());
    }
    if let Some(k) = chiave() {
        k.togli(TORNEO_FIRMATO);
        k.scrivi_numero(TORNEO_SCADENZA, 0);
        k.scrivi_numero(TORNEO_APERTO, 0);
    }
    Ok(())
}

#[derive(Clone, Copy)]
pub struct Copertura {
    pub aperto: bool,
    tipo: Option<u32>,
    caricato_dopo_s: Option<u64>,
    pub con_windows: bool,
    rinvii: u32,
}
pub fn copertura() -> Copertura {
    let mut c = Copertura {
        aperto: torneo_aperto(),
        tipo: sc::tipo_avvio(DRIVER),
        caricato_dopo_s: driver::leggi::<AvvioOut>().filter(|a| a.flags & 1 != 0).map(|a| a.caricato.v() / 10_000_000),
        con_windows: false,
        rinvii: numero(RIAVVIO_RINVII).unwrap_or(0),
    };
    c.con_windows = c.tipo == Some(sc::AVVIO_SISTEMA) && c.caricato_dopo_s.is_some_and(|s| s <= AVVIO_ENTRO_S);
    if c.con_windows && c.rinvii != 0 {
        // Riavvio riuscito: il conto dei rinvii riparte.
        if let Some(k) = chiave() {
            k.scrivi_numero(RIAVVIO_RINVII, 0);
            k.scrivi_numero(RIAVVIO_FORZATO, 0);
        }
        c.rinvii = 0;
    }
    c
}
impl Valore for Copertura {
    fn scrivi(self, j: &mut Json) {
        Og(|j: &mut Json| {
            j.c("torneo_aperto", self.aperto);
            j.c("tipo_avvio", self.tipo);
            j.c("caricato_dopo_secondi", self.caricato_dopo_s);
            j.c("partito_con_windows", self.con_windows);
            j.c("riavvio_necessario", self.aperto && !self.con_windows);
            j.c("rinvii", self.rinvii);
        })
        .scrivi(j);
    }
}

/// Un riavvio forzato in attesa: quando doveva partire (ms dall'accensione) e quante volte lo si è rimesso.
static FORZATO: Blocco<(Option<u64>, u32)> = Blocco::nuovo((None, 0));

fn conto(secondi: u32, forzato: bool) -> Result<(), u32> {
    let testo = if forzato {
        larga!(
            "iYokai AC riavvia il PC tra un minuto: il torneo inizia tra poco e il controllo deve partire con Windows. \
             I programmi aperti verranno chiusi e il lavoro non salvato andra' perso."
        )
    } else {
        larga!(
            "iYokai AC deve riavviare il PC per attivare il controllo fin dall'accensione del torneo. \
             Salva il lavoro aperto: puoi annullare con shutdown /a."
        )
    };
    sistema::riavvia(testo, secondi, forzato)?;
    FORZATO.con(|f| f.0 = forzato.then(|| sistema::tick() + u64::from(secondi) * 1000));
    Ok(())
}
/// Chi annulla con «shutdown /a» non annulla il riavvio forzato: se il PC è ancora acceso lo si rimette, con un tetto.
pub fn vigila() {
    let ora = sistema::tick();
    let scaduto = FORZATO.con(|f| f.0.take_if(|quando| ora >= *quando + MARGINE_MS).is_some() && f.1 < RIPROGRAMMA_MAX);
    if !scaduto || PULITO.load(Ordering::Acquire) || !torneo_aperto() || copertura().con_windows {
        return;
    }
    FORZATO.con(|f| f.1 += 1);
    let _ = conto(FORZATO_S, true);
}

pub enum Riavvio {
    Ora,
    Attesa,
    Forzato,
    /// Un nuovo conto di tanti secondi, una volta sola.
    Rimanda(u32),
}
pub fn riavvia(come: &Riavvio) -> Result<(), u32> {
    if !torneo_aperto() {
        return Err(E_TORNEO_CHIUSO);
    }
    match *come {
        Riavvio::Ora => conto(10, false),
        Riavvio::Attesa => conto(ATTESA_S, false),
        Riavvio::Forzato => {
            if copertura().con_windows {
                return Err(E_RIAVVIO_INUTILE);
            }
            chiave().map(|k| k.scrivi_numero(RIAVVIO_FORZATO, 1));
            sistema::annulla_riavvio(); // un conto già partito si sostituisce con quello forzato
            conto(FORZATO_S, true)
        }
        Riavvio::Rimanda(secondi) => {
            let usati = numero(RIAVVIO_RINVII).unwrap_or(0);
            if usati >= 1 {
                return Err(E_RINVIO_USATO);
            }
            let forzato = numero(RIAVVIO_FORZATO) == Some(1);
            // Il rinvio si conta prima: se il nuovo conto non parte, il giocatore non ne guadagna un altro.
            chiave().map(|k| k.scrivi_numero(RIAVVIO_RINVII, usati + 1));
            sistema::annulla_riavvio();
            conto(secondi, forzato)
        }
    }
}

/// Pulizia (D197): via tutta la nostra chiave di registro, e non si ricrea.
pub fn pulisci_registro() -> bool {
    PULITO.store(true, Ordering::Release);
    registro::cancella(CHIAVE)
}
