//! ac_driver/rust/servizio/src/hwid.rs
//! ===================================
//! Sezione `hwid`: identificativi del PC (solo SHA-256, il server li rifà in HMAC) e tracce dei cambi fatti dopo l'installazione
//! di Windows. Solo conteggi e ore, mai nomi: disco di sistema, schede di rete PCI e TPM comparsi o tolti, `setupapi.dev.log`,
//! MAC scelti a mano, driver installati e poi tolti, servizi installati dopo. Il server conta quante cose coincidono.
//! Funzioni coperte: D205
use crate::json::Json;
use crate::pezzi;
use crate::win::cripto::sha256;
use crate::win::dispositivi::{self as disp, Dispositivo, GUID, Insieme, Nodo};
use crate::win::domande::Domanda;
use crate::win::file::{self, File};
use crate::win::{ascii, inizia, larghi, registro, registro_eventi, sistema, uguali, unisci};
use alloc::vec::Vec;
use iyac_analisi::identita::*;
use iyac_analisi::smbios;
use iyac_analisi::testi::{Testo, inizia_con, le32};

const SECONDO: u64 = 10_000_000;
const DAL_1601: u64 = 11_644_473_600;
/// I primi 10 minuti sono ancora l'installazione; «dopo» è la prima settimana.
const MARGINE_S: u64 = 600;
const FINESTRA_S: u64 = 7 * 24 * 3600;
const REGISTRO_MAX: u64 = 4 << 20;
const EVENTI_MAX: u64 = 1000;
const DRIVER_MAX: usize = 256;
const TOLTI_MAX: u32 = 8;
const DISPOSITIVI_MAX: u32 = 512;
const PADRI_MAX: usize = 16;

const WINDOWS_NT: &[u16] = larga!(r"SOFTWARE\Microsoft\Windows NT\CurrentVersion");
const SERVIZI: &[u16] = larga!(r"SYSTEM\CurrentControlSet\Services");
const CLASSE_RETE: &[u16] = larga!(r"SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}");

/// FILETIME: installazione, inizio di «dopo» e fine della prima settimana.
struct Tempi {
    inizio: u64,
    soglia: u64,
    fine: u64,
}

/// Esterno se lo dice l'istanza o un nodo della catena dei padri (rimovibile, USB, SD, `ROOT\`).
fn esterno(nodo: Nodo, istanza: &[u8]) -> bool {
    if istanza_esterna(istanza) {
        return true;
    }
    let mut n = nodo;
    for _ in 0..PADRI_MAX {
        if n.rimovibile() {
            return true;
        }
        let Some((padre, id)) = n.padre().and_then(|p| Some((p, ascii(&p.istanza()?)))) else { return false };
        if inizia_con(&id, b"HTREE\\ROOT") {
            return false;
        }
        if antenato_esterno(&id, false) {
            return true;
        }
        n = padre;
    }
    false
}

/// Il nodo del disco che contiene Windows.
fn disco_sistema() -> Option<Nodo> {
    let volume = File::domande(&unisci(&[larga!(r"\\.\"), &file::unita_sistema()?]))?;
    let mut b = [0; 32]; // VOLUME_DISK_EXTENTS con un disco solo
    volume.chiedi(Domanda::DischiDelVolume, &[], &mut b).filter(|&n| n >= 12 && le32(&b) == 1)?;
    let numero = le32(&b[8..]);
    let insieme = Insieme::interfacce(&disp::INTERFACCIA_DISCO)?;
    insieme.percorsi(&disp::INTERFACCIA_DISCO, 64).find_map(|(d, percorso)| {
        let mut b = [0; 12]; // STORAGE_DEVICE_NUMBER
        let n = File::domande(&percorso)?.chiedi(Domanda::NumeroDisco, &[], &mut b)?;
        (n == b.len() && le32(&b[4..]) == numero).then(|| d.nodo())
    })
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Tipo {
    Disco,
    Rete,
    Tpm,
}
struct Classe {
    nome: &'static str,
    tipo: Tipo,
    guid: GUID,
    presenti: u32,
    tolti: u32,
    nuovi: u32,
    /// Il primo installato dopo la soglia (FILETIME).
    primo: Option<u64>,
}
impl Classe {
    const fn nuova(nome: &'static str, tipo: Tipo, guid: GUID) -> Self {
        Self { nome, tipo, guid, presenti: 0, tolti: 0, nuovi: 0, primo: None }
    }
    /// L'istanza se il dispositivo conta: rete solo PCI e fissa, disco solo interno, TPM tutti.
    fn tiene(&self, d: &Dispositivo) -> Option<Vec<u8>> {
        let id = ascii(&d.nodo().istanza()?);
        let fuori = (self.tipo == Tipo::Rete && !inizia_con(&id, b"PCI\\")) || (self.tipo != Tipo::Tpm && esterno(d.nodo(), &id));
        (!fuori).then_some(id)
    }
    /// Presenti e nuovi; tolti solo se tolti nella finestra. Per il disco conta solo quello di sistema, e se un disco tolto ha lo
    /// stesso modello è lo stesso disco rienumerato (driver RST o VMD), non un cambio.
    fn conta(&mut self, t: &Tempi, sistema: Option<Nodo>) {
        let mut modello: Option<Testo<64>> = None;
        let mut disco_nuovo = None;
        let Some(insieme) = Insieme::presenti(&self.guid) else { return };
        for d in insieme.dispositivi(DISPOSITIVI_MAX) {
            let Some(id) = self.tiene(&d) else { continue };
            self.presenti += 1;
            let disco = self.tipo == Tipo::Disco;
            if disco && sistema != Some(d.nodo()) {
                continue;
            }
            if disco {
                modello = disco_modello(&id);
            }
            let Some(prima) = d.data(&disp::PRIMA_INSTALLAZIONE).filter(|&p| p > t.soglia) else { continue };
            if disco {
                disco_nuovo = Some(prima);
            } else {
                self.nuovi += 1;
                self.primo = Some(self.primo.map_or(prima, |p| p.min(prima)));
            }
        }
        let Some(insieme) = Insieme::tutti(&self.guid) else { return };
        let mut rienumerato = false;
        for d in insieme.dispositivi(DISPOSITIVI_MAX).filter(|d| !d.nodo().presente()) {
            let Some(id) = self.tiene(&d) else { continue };
            if let (Some(m), Some(altro)) = (&modello, disco_modello(&id))
                && m.s() == altro.s()
            {
                rienumerato = true;
                continue;
            }
            let tolto = d.data(&disp::ULTIMA_RIMOZIONE).is_some_and(|q| nella_finestra(q, t.soglia, t.fine));
            self.tolti += u32::from(tolto && self.tolti < TOLTI_MAX);
        }
        if let Some(p) = disco_nuovo.filter(|_| !rienumerato) {
            (self.nuovi, self.primo) = (1, Some(p));
        }
    }
}

/// UTC in ora locale AAAAMMGGhhmmss, come in `setupapi.dev.log`, e ritorno.
fn locale(v: u64) -> u64 {
    let d = sistema::locale(v).and_then(sistema::data);
    d.map_or(0, |d| d.into_iter().fold(0, |n, x| n * 100 + u64::from(x)))
}
fn da_locale(mut v: u64) -> Option<u64> {
    let mut d = [0; 6];
    for x in d[1..].iter_mut().rev() {
        *x = (v % 100) as u16;
        v /= 100;
    }
    d[0] = v as u16;
    sistema::da_locale(d)
}
/// La coda di `setupapi.dev.log`, contata dopo la soglia.
fn registro_setup(soglia: u64) -> Option<Setupapi> {
    let f = File::leggi(&unisci(&[&file::cartella_windows()?, larga!(r"\INF\setupapi.dev.log")]))?;
    let tutto = f.byte()?;
    let n = tutto.min(REGISTRO_MAX);
    let mut testo = alloc::vec![0; n as usize];
    let letti = f.vai(tutto - n).then(|| f.prendi(&mut testo))??;
    Some(setupapi(&testo[..letti], locale(soglia)))
}

/// La cartella di Discord più vecchia tra gli utenti e il profilo più vecchio (FILETIME, 0 se non c'è).
fn profili() -> (u64, u64) {
    let (mut discord, mut profilo) = (u64::MAX, u64::MAX);
    let base = file::unita_sistema().map(|u| unisci(&[&u, larga!(r"\Users\")]));
    for (base, v) in base.iter().filter_map(|b| Some((b, file::elenca(b)?))).flat_map(|(b, c)| c.map(move |v| (b, v))) {
        if !v.cartella() || v.rimando() || v.nome[0] == u16::from(b'.') {
            continue;
        }
        // Public e Default li crea l'installazione: non sono di una persona.
        if !uguali(&v.nome, &larghi("Public")[..6]) && !uguali(&v.nome, &larghi("Default")[..7]) {
            profilo = profilo.min(v.creata);
        }
        if let Some(q) = file::creato(&unisci(&[base, &v.nome, larga!(r"\AppData\Local\Discord")])) {
            discord = discord.min(q);
        }
    }
    let zero = |v| if v == u64::MAX { 0 } else { v };
    (zero(discord), zero(profilo))
}
/// Un aggiornamento di funzionalità di Windows lascia la chiave `Setup\Source OS (…)`.
fn source_os() -> bool {
    registro::apri(larga!(r"SYSTEM\Setup")).is_some_and(|k| k.nomi_sotto(256).any(|n| inizia(&n, larga!("Source OS"))))
}

/// Schede di rete fisiche sul bus PCI con un MAC scelto nel registro dopo l'installazione.
fn mac_sovrascritti(soglia: u64) -> usize {
    let Some(classe) = registro::apri(CLASSE_RETE) else { return 0 };
    let scelto = |i| {
        let k = classe.sotto(&larghi(&scritto!("{i:04}")))?;
        k.testo::<128>(larga!("NetworkAddress")).filter(|t| !t.is_empty())?;
        let caratteristiche = k.numero(larga!("Characteristics"))?;
        let istanza = ascii(&k.testo::<400>(larga!("DeviceInstanceID"))?);
        (mac_fisico(caratteristiche, &istanza) && k.scritta()? > soglia).then_some(())
    };
    (0..100).filter_map(scelto).count()
}

/// La ricerca degli eventi 7045 (servizio installato) tra due istanti.
fn domanda_7045(da: u64, a: u64) -> Option<Vec<u16>> {
    let t = |v| {
        let [anno, mese, giorno, ore, minuti, secondi] = sistema::data(v)?;
        Some(scritto!("{anno:04}-{mese:02}-{giorno:02}T{ore:02}:{minuti:02}:{secondi:02}.000Z"))
    };
    let (da, a) = (t(da)?, t(a)?);
    Some(larghi(&scritto!("*[System[(EventID=7045) and TimeCreated[@SystemTime>='{da}' and @SystemTime<='{a}']]]")))
}
/// Driver del kernel installati nella finestra il cui file non c'è più.
fn driver_senza_file(t: &Tempi) -> u32 {
    let mut quanti = 0;
    let pronti = || Some((file::cartella_windows()?, registro::apri(SERVIZI)?, domanda_7045(t.soglia, t.fine)?));
    let Some((windows, servizi, domanda)) = pronti() else { return 0 };
    let windows = crate::win::fino_a_zero(&windows);
    registro_eventi::testi(&domanda, larga!("Event/EventData/Data[@Name='ServiceName']"), DRIVER_MAX, |nome| {
        let nome = unisci(&[nome]);
        let tolto = || {
            servizi.numero_di(&nome, larga!("Type")).filter(|t| matches!(t, 1 | 2))?;
            let immagine = servizi.testo_di::<520>(&nome, larga!("ImagePath"))?;
            let p = percorso_driver::<324>(&immagine, windows)?;
            file::manca(&unisci(&[&p.c[..p.n]])).then_some(())
        };
        quanti += u32::from(tolto().is_some());
    });
    quanti
}

fn tracce(j: &mut Json, installata: Option<u32>) {
    let mut classi = [
        Classe::nuova("disco_sistema", Tipo::Disco, disp::DISCHI),
        Classe::nuova("rete_pci", Tipo::Rete, disp::RETE),
        Classe::nuova("tpm", Tipo::Tpm, disp::TPM),
    ];
    let ora = sistema::adesso();
    let (discord, profilo) = profili();
    let t = installata.map(|i| {
        let inizio = (u64::from(i) + DAL_1601) * SECONDO;
        Tempi { inizio, soglia: inizio + MARGINE_S * SECONDO, fine: inizio + FINESTRA_S * SECONDO }
    });
    let t = t.as_ref();
    if let Some(t) = t {
        let sistema = disco_sistema();
        classi.iter_mut().for_each(|c| c.conta(t, sistema));
    }
    let setup = t.and_then(|t| registro_setup(t.soglia));
    let ore = |quando: Option<u64>| t.and_then(|t| ore_dopo(t.inizio, quando?));

    j.c("installazione_ore", ore(Some(ora)));
    j.c("aggiornamento", t.map(|t| aggiornamento_funzionalita(source_os(), profilo, t.inizio)));
    j.c("discord_dopo_ore", ore(Some(discord)));
    j.c("mac_sovrascritti", t.map_or(0, |t| mac_sovrascritti(t.soglia)));
    j.c("driver_senza_file", t.map_or(0, driver_senza_file));
    j.c("servizi_dopo", t.and_then(|t| registro_eventi::conta(&domanda_7045(t.soglia, ora)?, EVENTI_MAX)));
    match setup {
        None => j.c("setupapi", None::<u32>),
        Some(s) => j.og("setupapi", |j| {
            j.c("sezioni_dopo", s.sezioni);
            j.c("tpm_dopo", s.tpm);
            j.c("disco_dopo", s.disco);
            j.c("tpm_primo_dopo_ore", if s.primo == 0 { None } else { ore(da_locale(s.primo)) });
        }),
    }
    j.li("dispositivi", |j| {
        for c in t.iter().flat_map(|_| &classi) {
            j.og_voce(|j| {
                j.c("classe", c.nome);
                j.c("presenti", c.presenti);
                j.c("tolti", c.tolti);
                j.c("nuovi_dopo", c.nuovi);
                j.c("primo_dopo_ore", ore(c.primo));
            });
        }
    });
}

/// MachineGuid in minuscolo.
fn machine_guid() -> Option<Vec<u8>> {
    let t = registro::leggi_testo::<128>(larga!(r"SOFTWARE\Microsoft\Cryptography"), larga!("MachineGuid"), registro::A64)?;
    let pulito = !t.is_empty() && t.iter().all(|c| (0x20..=0x7E).contains(c));
    pulito.then(|| ascii(&t).to_ascii_lowercase())
}

pub fn scrivi(j: &mut Json) {
    let grezza = sistema::smbios();
    let tabella = grezza.as_ref().and_then(|t| t.get(8..)).filter(|t| !t.is_empty());
    let id = tabella.and_then(smbios::identita);
    let id = id.as_ref();
    let installata = registro::leggi_numero(WINDOWS_NT, larga!("InstallDate"), registro::A64);
    let sha = |b: Option<&[u8]>| b.and_then(sha256);
    j.og("hwid", |j| {
        j.c("letto", id.is_some());
        j.c("sistema_seriale", sha(id.and_then(|i| i.sistema.as_ref()).map(Testo::s)));
        j.c("scheda_seriale", sha(id.and_then(|i| i.scheda.as_ref()).map(Testo::s)));
        j.c("uuid", sha(id.and_then(|i| i.uuid.as_ref()).map(|u| &u[..])));
        j.c("segnaposto", id.map_or(0, |i| i.segnaposto));
        j.c("telaio", id.map(|i| i.telaio).filter(|&t| t != 0));
        j.c("machine_guid", sha(machine_guid().as_deref()));
        j.c("installazione", sha(installata.map(u32::to_le_bytes).as_ref().map(|b| &b[..])));
        tracce(j, installata);
        pezzi::scrivi(j, tabella);
    });
}
