//! ac_driver/rust/servizio/src/pulizia.rs
//! ======================================
//! Comando PULIZIA: a fine torneo toglie tutto. Driver e servizio, i file, la chiave di registro e quella del torneo; cerca sui dischi
//! fissi copie dei file dell'AC, le cancella e le mette nel rapporto finale firmato. Una copia in uso fuori dalle nostre cartelle va
//! in `copie_non_tolte` (la vede lo staff), mai al riavvio. La ricerca ha un tetto di tempo e non segue giunzioni né link.
//! Funzioni coperte: #179, D197
use crate::contesto::{Contesto, ferma_fili};
use crate::eventi::senza_utente;
use crate::json::{Hex, Json, Larga, da_hex};
use crate::manomissione::coda_firmata;
use crate::nomi::{DRIVER, RAPPORTO_MAX, SERVIZIO};
use crate::sessione::nonce_valido;
use crate::win::cancella::{self, ERROR_FILE_NOT_FOUND, ERROR_PATH_NOT_FOUND, ERROR_SHARING_VIOLATION};
use crate::win::cripto::{Sha256, cancella_chiave_vecchia};
use crate::win::file::{self, File, Voce};
use crate::win::{inizia, sc, sistema::tick, uguali, unisci};
use crate::{avvio, rapporto, tpm};
use alloc::vec::Vec;
use iyac_analisi::testi::{le16, le32};

const IMPRONTE_MAX: usize = 64;
/// Copie tenute nel rapporto: oltre si contano.
const COPIE_MAX: usize = 200;
const COPIE_BYTE: usize = 420 * 1024;
const TEMPO_MS: u64 = 120_000;
/// I nostri file sono piccoli: oltre non si legge.
const FILE_BYTE: core::ops::RangeInclusive<u64> = 0x40..=64 << 20;
/// Percorsi più lunghi: la cartella si salta.
const PERCORSO_MAX: usize = 1024;
/// Come nel server: `X:\` e 256 caratteri.
const PERCORSO_RAPPORTO: usize = 259;

/// `<nonce>` e poi, una per riga, le impronte delle build che il Desktop chiede di cercare. Niente altro.
fn leggi(a: &[u8]) -> Option<(&[u8], Vec<Sha256>)> {
    let (nonce, resto) = a.split_at_checked(64).filter(|r| nonce_valido(r.0))?;
    let righe =
        resto.chunks(65).map(|r| Some(*da_hex(r.strip_prefix(b"\n")?, false)?.first_chunk::<32>().filter(|_| r.len() == 65)?));
    let impronte = righe.collect::<Option<Vec<_>>>().filter(|i| i.len() <= IMPRONTE_MAX)?;
    Some((nonce, impronte))
}

#[derive(PartialEq, Eq)]
enum Pe {
    No,
    SenzaAvviso,
    /// Ha la sezione dell'avviso: è un file dell'AC.
    Nostro,
}
/// Si leggono solo i primi 4 KB.
fn che_file(f: &File) -> Option<Pe> {
    let mut b = [0; 4096];
    let n = f.vai(0).then(|| f.prendi(&mut b))??;
    let b = b[..n].starts_with(b"MZ").then_some(&b[..n])?;
    let pe = b.get(le32(b.get(0x3C..0x40)?) as usize..)?;
    let testa = pe.get(..24).filter(|t| t.starts_with(b"PE\0\0"))?;
    let sezioni = pe.get(24 + le16(&testa[20..]) as usize..).unwrap_or(&[]).chunks_exact(40).take(le16(&testa[6..]) as usize);
    let avviso = |s: &[u8]| s.starts_with(b".iyavv\0\0");
    Some(if sezioni.into_iter().any(avviso) { Pe::Nostro } else { Pe::SenzaAvviso })
}

/// Un elenco di copie dentro il suo tetto di byte.
#[derive(Default)]
struct Copie(Vec<(Vec<u16>, Sha256)>, usize);
impl Copie {
    fn aggiungi(&mut self, percorso: &[u16], sha: Sha256) -> bool {
        let p = senza_utente(cancella::semplice(percorso));
        let byte = self.1 + 6 * p.len() + 100;
        let entra = self.0.len() < COPIE_MAX && byte <= COPIE_BYTE / 2 && p.len() <= PERCORSO_RAPPORTO;
        if entra {
            self.1 = byte;
            self.0.push((p, sha));
        }
        entra
    }
    fn scrivi(&self, j: &mut Json) {
        for (percorso, sha) in &self.0 {
            j.og_voce(|j| {
                j.c("percorso", Larga(percorso));
                j.c("sha256", Hex(sha));
            });
        }
    }
}

#[derive(Default)]
struct Pulizia {
    impronte: Vec<Sha256>,
    exe: Vec<u16>,
    driver: Vec<u16>,
    scadenza: u64,
    tempo_scaduto: bool,
    tolte: Copie,
    non_tolte: Copie,
    omesse: u32,
    file_rimossi: u32,
    al_riavvio: u32,
}
impl Pulizia {
    /// Un file nostro installato: subito, o al riavvio se è in uso (il servizio stesso).
    fn installato(&mut self, p: &[u16]) {
        match File::preso(p, true) {
            Ok(f) if f.cancella() => self.file_rimossi += 1,
            Err(ERROR_FILE_NOT_FOUND | ERROR_PATH_NOT_FOUND) => {}
            _ => self.al_riavvio += u32::from(cancella::al_riavvio(p)),
        }
    }
    /// Il driver, il servizio e la sua cartella con i dati.
    fn installati(&mut self) {
        if !self.driver.is_empty() {
            self.installato(&self.driver.clone());
        }
        let Some(barra) = self.exe.iter().rposition(|&c| c == u16::from(b'\\')) else { return };
        let nostra = unisci(&[&self.exe[..barra]]);
        // Prima i dati, poi la cartella principale: una cartella si toglie solo vuota. Mai attraverso una giunzione.
        for qui in [unisci(&[&nostra, larga!(r"\dati")]), nostra] {
            if file::attributi(&qui).is_none_or(|a| a & file::RIMANDO != 0) {
                continue;
            }
            for v in file::elenca(&qui).into_iter().flatten().filter(|v| !v.cartella() && !v.rimando()) {
                self.installato(&unisci(&[&qui, larga!(r"\"), &v.nome]));
            }
            if !matches!(cancella::cartella(&qui), Ok(()) | Err(ERROR_FILE_NOT_FOUND | ERROR_PATH_NOT_FOUND)) {
                cancella::al_riavvio(&qui);
            }
        }
    }

    /// Un file trovato sul disco: tutto sullo stesso handle.
    fn copia(&mut self, p: &[u16], v: &Voce) {
        let suo = |x: &[u16]| uguali(cancella::semplice(p), cancella::semplice(x));
        if !FILE_BYTE.contains(&v.byte) || suo(&self.exe) || suo(&self.driver) {
            return;
        }
        let mut in_uso = false;
        let preso = File::preso(p, true).or_else(|e| {
            in_uso = e == ERROR_SHARING_VIOLATION;
            if in_uso { File::preso(p, false) } else { Err(e) }
        });
        let Ok(f) = preso else { return };
        // L'impronta solo dove serve: PE con l'avviso, o PE col nome dei nostri file (le build vecchie senza avviso).
        let pe = f.byte().filter(|n| FILE_BYTE.contains(n)).and_then(|_| che_file(&f)).unwrap_or(Pe::No);
        if pe == Pe::No || (pe == Pe::SenzaAvviso && !inizia(&v.nome, larga!("iyac"))) || !f.vai(0) {
            return;
        }
        let Some(sha) = f.sha256().filter(|s| pe == Pe::Nostro || self.impronte.contains(s)) else { return };
        let tolta = !in_uso && f.cancella();
        self.file_rimossi += u32::from(tolta);
        let dove = if tolta { &mut self.tolte } else { &mut self.non_tolte };
        self.omesse += u32::from(!dove.aggiungi(p, sha));
    }
    fn in_tempo(&mut self) -> bool {
        self.tempo_scaduto = self.tempo_scaduto || tick() > self.scadenza;
        !self.tempo_scaduto
    }
    fn disco(&mut self, radice: &[u16]) {
        let mut pila = alloc::vec![unisci(&[larga!(r"\\?\"), radice])];
        while let Some(qui) = pila.pop().filter(|_| self.in_tempo()) {
            let barra = if qui[..qui.len() - 1].ends_with(&[b'\\'.into()]) { larga!("") } else { larga!(r"\") };
            for v in file::elenca(&qui).into_iter().flatten() {
                if !self.in_tempo() {
                    return;
                }
                let p = unisci(&[&qui, barra, &v.nome]);
                if v.rimando() || p.len() > PERCORSO_MAX {
                    continue;
                }
                if v.cartella() {
                    pila.push(p);
                } else {
                    self.copia(&p, &v);
                }
            }
        }
    }

    fn scrivi(&self, j: &mut Json) {
        j.li("copie_trovate", |j| self.tolte.scrivi(j));
        j.li("copie_non_tolte", |j| self.non_tolte.scrivi(j));
        j.c("copie_omesse", self.omesse);
        j.c("file_rimossi", self.file_rimossi);
        j.c("al_riavvio", self.al_riavvio);
        j.c("riavvio_necessario", true);
        j.c("tempo_scaduto", self.tempo_scaduto);
    }
}

/// `PULIZIA <nonce>[\n<sha256>]...` Falso se il comando non è valido.
pub fn esegui(c: &mut Contesto, a: &[u8], j: &mut Json) -> bool {
    let Some((nonce, impronte)) = leggi(a) else { return false };
    let (driver, exe) = (file::driver_installato().unwrap_or_default(), file::questo_exe().unwrap_or_default());
    let mut p = Pulizia { impronte, driver, exe, ..Pulizia::default() };
    // Le impronte dei file di adesso contano come quelle mandate dal Desktop.
    for f in [&p.driver, &p.exe].into_iter().filter(|f| !f.is_empty()) {
        p.impronte.extend(File::preso(f, false).ok().and_then(|f| f.sha256()));
    }
    // Il rapporto si scrive prima di togliere i file: la variante si calcola su quelli installati.
    let mut finale = c.firma.as_ref().map(|f| rapporto::costruisci(&c.elenco, nonce, Some(f), RAPPORTO_MAX - 4096));

    // Via il driver: niente più avvio con Windows, scaricato, servizio cancellato. Prima si fermano i fili che lo usano.
    ferma_fili();
    let _ = avvio::chiudi(); // se non riesce, qui sotto il servizio del driver si cancella comunque
    avvio::driver_ferma();
    sc::cancella(DRIVER, true);

    p.installati();
    p.scadenza = tick() + TEMPO_MS;
    for d in cancella::dischi_fissi() {
        p.disco(&d);
    }
    avvio::pulisci_registro();
    cancella_chiave_vecchia();
    sc::cancella(SERVIZIO, false); // sparisce quando si ferma, subito dopo questa risposta

    // Il rapporto finale firmato con la chiave del torneo, poi la chiave muore.
    let firmato = c.firma.as_ref().zip(finale.as_mut()).and_then(|(firma, r)| {
        if !r.riapri() {
            return None;
        }
        r.og("pulizia", |j| p.scrivi(j));
        r.grezzo("}");
        let f = (!r.troppo).then(|| firma.firma(r.testo()))??;
        j.grezzo(r.testo());
        coda_firmata(j, firma, &f);
        Some(())
    });
    if firmato.is_none() {
        j.svuota();
        j.grezzo("{");
        j.og("pulizia", |j| p.scrivi(j));
        j.grezzo("}");
    }
    c.firma = None;
    tpm::chiudi();
    c.finito = true;
    true
}
