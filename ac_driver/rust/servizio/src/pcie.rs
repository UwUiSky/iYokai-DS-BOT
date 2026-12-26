//! ac_driver/rust/servizio/src/pcie.rs
//! ===================================
//! Coerenza PCI Express: per ogni funzione legge i 4 KB dal driver, confronta il collegamento con quello della porta sopra, controlla
//! che Windows abbia creato la funzione vera (scheda di rete, disco, audio, hub USB). Le sonde sui dispositivi senza driver e le
//! domande a tempi casuali si fanno solo a torneo aperto.
//! Funzioni coperte: D189, D190, D210
use crate::avvio::torneo_aperto;
use crate::json::{Json, Li, Segnali, bit};
use crate::win::cripto::casuale32;
use crate::win::dispositivi::Insieme;
use crate::win::filo::Blocco;
use crate::win::protocollo::{self as p, Pci, PciEstesoIn, PciEstesoOut, PciOut, SondaIn, SondaOut, Testa};
use crate::win::{driver, rete, sistema::tick, uguali};
use alloc::vec::Vec;
use core::sync::atomic::{AtomicBool, Ordering::SeqCst};
use iyac_analisi::pcie::{self as an, Info};

const FUNZIONI_MAX: usize = 256;
const CASUALI_MAX: usize = 64;

/// A torneo aperto le sonde sono accese da sole, come il server le aspetta: spegnerle vuole la sua autorizzazione.
static SPENTE: AtomicBool = AtomicBool::new(false);
pub fn sonde_accese() -> bool {
    !SPENTE.load(SeqCst) && torneo_aperto()
}
/// Si accendono solo a torneo aperto.
pub fn sonde(accese: bool) -> bool {
    if accese && !torneo_aperto() {
        return false;
    }
    SPENTE.store(!accese, SeqCst);
    true
}

/// Le voci di una pagina del driver.
pub trait Pagina: p::Risposta {
    type Voce;
    /// Totale, primo indice, voci.
    fn voci(&self) -> Option<(u32, u32, &[Self::Voce])>;
}
/// Legge tutte le pagine; rende il totale e se è andata a buon fine.
pub fn pagine<R: Pagina>(mut f: impl FnMut(&R::Voce)) -> (u32, bool) {
    let (mut da, mut totale) = (0, 0);
    loop {
        let r = driver::leggi_con::<_, R>(&p::PaginaIn::da(da));
        let Some((t, _, voci)) = r.as_ref().and_then(|r| r.voci()).filter(|v| v.1 == da) else { return (totale, false) };
        totale = t;
        voci.iter().for_each(&mut f);
        let n = voci.len() as u32;
        if n == 0 || da + n >= totale || da + n > p::INDICE_MAX {
            return (totale, true);
        }
        da += n;
    }
}
impl Pagina for PciOut {
    type Voce = Pci;
    fn voci(&self) -> Option<(u32, u32, &[Pci])> {
        Some((self.totale, self.da, self.voci.get(..self.n as usize)?))
    }
}

struct Funzione {
    bus: u32,
    /// Dispositivo nei 16 bit alti, funzione nei bassi.
    indirizzo: u32,
    con_driver: bool,
    config: Option<[u8; 256]>,
}
impl Funzione {
    fn classe(&self) -> (u8, u8) {
        self.config.map_or((0, 0), |c| (c[0x0B], c[0x0A]))
    }
    /// Tipo di header: 0 dispositivo, 1 ponte.
    fn header(&self) -> Option<u8> {
        self.config.map(|c| c[0x0E] & 0x7F)
    }
    /// I 4 KB dal driver.
    fn estesa(&self) -> Option<alloc::boxed::Box<PciEstesoOut>> {
        driver::leggi_con(&PciEstesoIn::di(self.bus, self.indirizzo))
            .filter(|r: &alloc::boxed::Box<PciEstesoOut>| r.byte as usize <= an::BYTE)
    }
    /// Se i 4 KB non si leggono si ripiega sui 256 byte già letti.
    fn info(&self) -> Info {
        match (self.estesa(), &self.config) {
            (Some(r), _) => an::analizza(&r.config[..r.byte as usize]),
            (None, Some(c)) => an::analizza(c),
            (None, None) => Info::default(),
        }
    }
    fn testa(&self, j: &mut Json) {
        j.c("bus", self.bus);
        j.c("dispositivo", self.indirizzo >> 16);
        j.c("funzione", self.indirizzo & 0xFFFF);
    }
}
fn funzioni() -> Vec<Funzione> {
    let mut v = Vec::new();
    pagine::<PciOut>(|r| {
        let serve = p::PCI_BUS | p::PCI_INDIRIZZO;
        if r.flags & serve == serve && v.len() < FUNZIONI_MAX {
            let letta = r.flags & p::PCI_CONFIG != 0 && r.config_byte >= 64;
            v.push(Funzione {
                bus: r.bus,
                indirizzo: r.indirizzo,
                con_driver: r.flags & p::PCI_HA_DRIVER != 0,
                config: letta.then_some(r.config),
            });
        }
    });
    v
}

/// La funzione esiste davvero per Windows? `None`: non si applica o non si sa.
fn presente(f: &Funzione, insieme: Option<&Insieme>) -> Option<bool> {
    let cerca = f.con_driver && f.header() == Some(0) && matches!(f.classe(), (0x02, _) | (0x01, 0x08) | (0x04 | 0x0C, 0x03));
    let d = insieme
        .filter(|_| cerca)?
        .dispositivi(u32::MAX)
        .find(|d| d.bus() == Some(f.bus) && d.indirizzo() == Some(f.indirizzo))?;
    if f.classe().0 != 0x02 {
        return Some(d.nodo().ha_figli()); // disco, hub radice o dispositivi audio
    }
    let id = d.chiave_driver()?.testo::<80>(larga!("NetCfgInstanceId"))?;
    let schede = rete::schede();
    if schede.is_empty() {
        return None;
    }
    Some(schede.iter().any(|s| s.fisica && uguali(&s.nome, &id)))
}

/// Il ponte la cui rete secondaria è il bus del dispositivo.
fn porta_sopra<'a>(tutte: &'a [Funzione], f: &Funzione) -> Option<&'a Funzione> {
    let sotto = |p: &&Funzione| p.header() == Some(1) && p.config.is_some_and(|c| u32::from(c[0x19]) == f.bus & 0xFF);
    tutte.iter().find(sotto).filter(|_| f.bus != 0)
}

fn funzione(j: &mut Json, tutte: &[Funzione], f: &Funzione, insieme: Option<&Insieme>, s: &mut Segnali) {
    let info = f.info();
    if f.config.is_none() || !info.ha_pcie {
        return;
    }
    let porta = porta_sopra(tutte, f).map(Funzione::info);
    let aer = an::aer_porta(porta.as_ref());
    let mut m = an::confronta(&info, porta.as_ref());
    if f.bus == 0 {
        m &= !an::S_PORTA_ASSENTE; // sul bus 0 non c'è porta sopra
    }
    let windows = presente(f, insieme);
    s.se(windows == Some(false), "funzione_windows_assente");
    s.se(m & an::S_LINK_DIVERSO != 0, "pcie_link_incoerente");
    s.se(m & an::S_ATS_ABILITATO != 0, "pcie_ats_abilitato");
    let storta = an::S_CATENA_ROTTA | an::S_DSN_ZERO | an::S_LINK_OLTRE_MASSIMO | an::S_TIPO_PORTA_STRANO;
    s.se(m & storta != 0, "pcie_configurazione_incoerente");
    s.se(aer & an::A_NON_CORREGGIBILE != 0, "porta_aer_non_correggibile");
    s.se(m & an::S_SRIOV_INCOERENTE != 0, "pcie_sriov_incoerente");
    s.se(m & an::S_ROM_ACCESA != 0, "pcie_rom_abilitata");
    j.og_voce(|j| {
        f.testa(j);
        j.c("tipo_porta", info.tipo_porta);
        j.c("velocita", info.corrente.velocita);
        j.c("velocita_max", info.massimo.velocita);
        j.c("larghezza", info.corrente.larghezza);
        j.c("larghezza_max", info.massimo.larghezza);
        j.c("spazio_esteso", info.spazio_esteso);
        j.li("capacita_estese", |j| info.capacita().iter().for_each(|c| j.voce(c.0)));
        j.c("vpd", info.vpd);
        j.c("rom_registro", info.rom.unwrap_or(0));
        j.c("rom_abilitata", info.rom_abilitata());
        j.c("sriov", info.sriov.is_some());
        if let Some(v) = &info.sriov {
            j.c("sriov_acceso", v.abilitato);
            j.c("sriov_totali", v.totali);
            j.c("sriov_attivi", v.attivi);
            j.c("sriov_id_vf", v.id_vf);
        }
        j.c("firma_capacita", info.firma);
        j.c("compatibile_xilinx7", info.xilinx7);
        j.c("aer_porta", aer);
        j.c("funzione_windows", windows.map_or("non_applicabile", |v| if v { "presente" } else { "assente" }));
        j.c("segnali", bit(m, &an::NOMI));
    });
}

const BAR_LETTI: u32 = 0x08;
const SCRITTA: u32 = 0x10;
const ACCETTATA: u32 = 0x20;
const RIPRISTINATA: u32 = 0x40;
const BAR_FUORI: u32 = 0x200;

/// Sonda su un dispositivo senza driver.
fn sonda(j: &mut Json, f: &Funzione, s: &mut Segnali) {
    const BAR_E_SCRITTURA: u32 = 0x01 | 0x02;
    let testa = Testa::di::<SondaIn>();
    let r = driver::leggi_con::<_, SondaOut>(&SondaIn {
        testa,
        bus: f.bus,
        indirizzo: f.indirizzo,
        flags: BAR_E_SCRITTURA,
        riservato: 0,
    });
    s.se(r.is_none(), "sonda_non_eseguita");
    j.og_voce(|j| {
        f.testa(j);
        j.c("eseguita", r.is_some());
        let Some(r) = r else { return };
        let bar = || r.bar.iter().enumerate().filter(|b| r.bar_validi & 1 << b.0 != 0).map(|b| b.1);
        j.c("flag", r.flags);
        j.c("bar_letti", r.bar_validi);
        j.li("latenza", |j| [r.latenza_prima, r.latenza_scritta, r.latenza_dopo].into_iter().for_each(|v| j.voce(v)));
        j.li("bar_parole", |j| bar().for_each(|b| j.voce(Li(|j: &mut Json| b.iter().for_each(|&v| j.voce(v))))));
        // Un campo che in PCI Express resta 0 e invece tiene il valore scritto: dispositivo emulato.
        s.se(r.flags & ACCETTATA != 0, "sonda_scrittura_accettata");
        s.se(r.flags & SCRITTA != 0 && r.flags & RIPRISTINATA == 0, "sonda_ripristino_fallito");
        // Un BAR fuori dalle risorse che Windows ha dato a questo dispositivo non si legge: indirizzo falso o rubato.
        s.se(r.flags & BAR_FUORI != 0, "bar_fuori_risorse");
        let vuoto = |b: &[u32; 4]| b.iter().all(|&v| v == 0) || b.iter().all(|&v| v == u32::MAX);
        s.se(r.flags & BAR_LETTI != 0 && bar().any(vuoto), "bar_identita_vuoto");
    });
}

/// Domande vere e false a tempi casuali.
struct Casuali {
    /// Quando (tick) la prossima domanda.
    prossima: Option<u64>,
    domande: u32,
    vere: u32,
    false_: u32,
    diverse: u32,
    false_sbagliate: u32,
    /// Bus, indirizzo e impronta delle funzioni già viste.
    note: Vec<(u32, u32, u32)>,
}
static CASUALI: Blocco<Casuali> =
    Blocco::nuovo(Casuali { prossima: None, domande: 0, vere: 0, false_: 0, diverse: 0, false_sbagliate: 0, note: Vec::new() });

impl Casuali {
    fn domanda(&mut self, f: &Funzione, cfg: &[u8], casuale: u32) {
        self.domande += 1;
        if an::sonda_falsa(casuale) {
            self.false_ += 1;
            let risposta = an::domanda_falsa(cfg, &an::analizza(cfg), casuale32());
            self.false_sbagliate += u32::from(risposta.is_some_and(|r| !r.1));
            return;
        }
        self.vere += 1;
        let h = an::impronta_stabile(cfg);
        if let Some(n) = self.note.iter_mut().find(|n| (n.0, n.1) == (f.bus, f.indirizzo)) {
            self.diverse += u32::from(n.2 != h); // identità cambiata mentre il PC è acceso
            n.2 = h;
        } else if self.note.len() < CASUALI_MAX {
            self.note.push((f.bus, f.indirizzo, h));
        }
    }
}

/// Una domanda a caso su una funzione a caso, solo letture.
pub fn campiona() {
    let prossima = || Some(tick() + 1000 * u64::from(an::sonda_attesa_secondi(casuale32())));
    let accese = sonde_accese();
    let tocca = CASUALI.con(|c| {
        c.prossima = if accese { c.prossima.or_else(prossima) } else { None };
        c.prossima.is_some_and(|p| tick() >= p)
    });
    if !tocca {
        return;
    }
    let tutte = funzioni();
    let casuale = casuale32();
    let scelta = (casuale as usize).checked_rem(tutte.len()).map(|i| &tutte[i]).filter(|f| f.config.is_some());
    if let Some((f, r)) = scelta.and_then(|f| Some((f, f.estesa()?))).filter(|r| r.1.byte >= 256) {
        CASUALI.con(|c| c.domanda(f, &r.config[..r.byte as usize], casuale));
    }
    CASUALI.con(|c| c.prossima = prossima());
}

pub fn scrivi(j: &mut Json, s: &mut Segnali) {
    let accese = sonde_accese();
    let tutte = funzioni();
    let insieme = Insieme::ogni_presente();
    j.li("pcie", |j| tutte.iter().for_each(|f| funzione(j, &tutte, f, insieme.as_ref(), s)));
    j.c("sonde_accese", accese);
    CASUALI.con(|c| {
        j.og("sonde_casuali", |j| {
            j.c("domande", c.domande);
            j.c("vere", c.vere);
            j.c("false", c.false_);
            j.c("diverse_da_prima", c.diverse);
            j.c("false_con_risposta", c.false_sbagliate);
        });
        s.se(c.diverse != 0, "pcie_identita_cambiata_nel_tempo");
        s.se(c.false_sbagliate != 0, "pcie_domanda_falsa_con_risposta");
    });
    if accese {
        let da_sondare = tutte.iter().filter(|f| !f.con_driver && f.header() == Some(0));
        j.li("sonde", |j| da_sondare.for_each(|f| sonda(j, f, s)));
    }
}
