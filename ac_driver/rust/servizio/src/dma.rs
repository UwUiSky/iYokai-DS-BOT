//! ac_driver/rust/servizio/src/dma.rs
//! ==================================
//! IOMMU: a torneo aperto, a tempi casuali, i registri d'errore letti dal driver e le voci WHEA; un errore sparito senza una voce
//! nuova è una traccia di chi pulisce. Identità dei dispositivi per i cloni: solo SHA-256 (il server li rifà in HMAC).
//! Funzioni coperte: D190
use crate::avvio::torneo_aperto;
use crate::json::{Json, Segnali};
use crate::pcie::pagine;
use crate::pezzi;
use crate::win::cripto::{Sha256, casuale32, sha256};
use crate::win::dispositivi::{Insieme, RETE};
use crate::win::domande::Domanda;
use crate::win::file::File;
use crate::win::filo::{Blocco, Evento};
use crate::win::protocollo::{self as p, IommuOut, PciEstesoIn, PciEstesoOut, PciOut};
use crate::win::{ascii, azzera, driver, larghi, registro_eventi, rete, uguali};
use alloc::vec::Vec;
use iyac_analisi::dma::{self as an, Errore, Foto};
use iyac_analisi::input::formato_seriale;
use iyac_analisi::pcie::{BYTE, CAP_DSN, analizza};
use iyac_analisi::testi::{le16, le32};

const WHEA_MAX: u64 = 100_000;
const SID_MAX: usize = 16;
const DSN_MAX: usize = 32;
const MAC_MAX: usize = 16;
const DISCHI_MAX: u32 = 16;
const MODELLO_MAX: usize = 40;

/// Flag di un'unità: AMD, registri letti, letture tutte a uno.
const AMD: u32 = 0x02;
const LETTA: u32 = 0x04;
const TUTTI_UNO: u32 = 0x08;
const HYPERVISOR: u32 = 0x04;

struct Stato {
    letture: u32,
    fallite: u32,
    whea_fallite: u32,
    senza_whea: u32,
    nuovi: u32,
    amd_mossi: u32,
    hypervisor: bool,
    unita: usize,
    unita_lette: usize,
    /// Errori e voci WHEA dell'ultima lettura, se si può confrontare.
    prima: Option<(Foto, u64)>,
    /// Coda del registro eventi di ogni unità AMD.
    amd_coda: Option<[u32; 8]>,
    /// Chi ha fatto errori nuovi, e quante volte.
    sorgenti: Vec<(u32, u32)>,
}
const NUOVO: Stato = Stato {
    letture: 0,
    fallite: 0,
    whea_fallite: 0,
    senza_whea: 0,
    nuovi: 0,
    amd_mossi: 0,
    hypervisor: false,
    unita: 0,
    unita_lette: 0,
    prima: None,
    amd_coda: None,
    sorgenti: Vec::new(),
};
static STATO: Blocco<Stato> = Blocco::nuovo(NUOVO);

fn foto(o: &IommuOut) -> Foto {
    let mut f = Foto::VUOTA;
    for (unita, x) in (0..).zip(&o.unita[..o.n as usize]).filter(|x| x.1.flags & LETTA != 0) {
        for e in &x.errori[..x.errori.len().min(x.n as usize)] {
            f.aggiungi(Errore { unita, indice: e.indice, sid: e.sid, motivo: e.motivo });
        }
    }
    f
}

impl Stato {
    fn conta_sorgenti(&mut self, dopo: &Foto) {
        for e in dopo.errori() {
            if self.prima.as_ref().is_some_and(|p| p.0.errori().contains(e)) {
                continue;
            }
            if let Some(s) = self.sorgenti.iter_mut().find(|s| s.0 == e.sid) {
                s.1 += 1;
            } else if self.sorgenti.len() < SID_MAX {
                self.sorgenti.push((e.sid, 1));
            }
        }
    }
    /// Registri dal driver, voci WHEA, confronto con la lettura di prima.
    fn leggi(&mut self) {
        let Some(o) = driver::leggi::<IommuOut>().filter(|o| o.n as usize <= o.unita.len()) else {
            self.fallite += 1;
            return;
        };
        // Subito dopo i registri: una voce scritta in mezzo fa solo perdere un segnale.
        let whea = registro_eventi::conta(larga!("*[System[Provider[@Name='Microsoft-Windows-WHEA-Logger']]]"), WHEA_MAX);
        let dopo = foto(&o);
        self.letture += 1;
        self.hypervisor = o.flags & HYPERVISOR != 0;
        self.conta_sorgenti(&dopo);
        if let Some((prima, w)) = &self.prima {
            self.nuovi += an::spariti(&dopo, prima);
            self.senza_whea += whea.map_or(0, |whea| an::cancellati_senza_whea(prima, &dopo, *w, whea));
        }
        self.whea_fallite += u32::from(whea.is_none());
        let unita = &o.unita[..o.n as usize];
        let mut code = self.amd_coda.unwrap_or_default();
        for (x, coda) in unita.iter().zip(&mut code).filter(|x| x.0.flags & (AMD | LETTA) == AMD | LETTA) {
            self.amd_mossi += u32::from(self.amd_coda.is_some() && x.eventi_coda != *coda);
            *coda = x.eventi_coda;
        }
        self.amd_coda = Some(code);
        self.unita = unita.len();
        self.unita_lette = unita.iter().filter(|x| x.flags & (LETTA | TUTTI_UNO) == LETTA).count();
        self.prima = whea.map(|w| (dopo, w)); // senza WHEA la lettura dopo non si può confrontare
    }
}

pub fn segui(ferma: &Evento) {
    while ferma.passa(1000 * an::attesa_secondi(casuale32())) {
        if torneo_aperto() {
            STATO.con(Stato::leggi);
        }
    }
    STATO.con(|s| *s = NUOVO); // fine della sessione: si dimentica tutto
}

struct Pci {
    /// Bus, dispositivo e funzione come li scrive l'IOMMU.
    bdf: u32,
    ven: u32,
    dev: u32,
    classe: u32,
    /// Device Serial Number: metà bassa e alta.
    dsn: Option<(u32, u32)>,
}
fn dsn(bus: u32, indirizzo: u32) -> Option<(u32, u32)> {
    let r = driver::leggi_con::<_, PciEstesoOut>(&PciEstesoIn::di(bus, indirizzo))?;
    let cfg = r.config.get(..r.byte as usize).filter(|c| (256..=BYTE).contains(&c.len()))?;
    let info = analizza(cfg);
    let da = |c: &(u32, u32)| cfg.get(c.1 as usize + 4..c.1 as usize + 12);
    let b = info.capacita().iter().filter(|c| c.0 == CAP_DSN).find_map(da)?;
    Some((le32(b), le32(&b[4..])))
}
/// I dispositivi PCI, e se almeno una pagina si è letta.
fn elenca_pci() -> (Vec<Pci>, bool) {
    let mut v = Vec::new();
    let mut letto = false;
    let (_, tutto) = pagine::<PciOut>(|r| {
        letto = true;
        let serve = p::PCI_BUS | p::PCI_INDIRIZZO;
        if r.flags & serve == serve {
            let c = if r.config_byte >= 12 { &r.config[..] } else { &[0; 12] };
            v.push(Pci {
                bdf: (r.bus & 0xFF) << 8 | (r.indirizzo >> 16 & 0x1F) << 3 | r.indirizzo & 7,
                ven: le16(c),
                dev: le16(&c[2..]),
                classe: le32(&c[8..]) >> 8,
                dsn: dsn(r.bus, r.indirizzo),
            });
        }
    });
    (v, letto || tutto)
}

struct Mac {
    ven: u32,
    dev: u32,
    usb: bool,
    mac: [u8; 6],
}
/// VEN e DEV (PCI) o VID e PID (USB) dal primo ID hardware. `None`: scheda virtuale, non ha un MAC suo.
fn chi_e(id: &[u8]) -> Option<(u32, u32, bool)> {
    let hex4 = |b: &[u8]| u32::from_str_radix(core::str::from_utf8(b).ok().filter(|t| !t.starts_with('+'))?, 16).ok();
    let id = id.get(..21)?.to_ascii_uppercase();
    let usb = match (&id[..8], &id[12..17]) {
        (b"PCI\\VEN_", b"&DEV_") => false,
        (b"USB\\VID_", b"&PID_") => true,
        _ => return None,
    };
    Some((hex4(&id[8..12])?, hex4(&id[17..21])?, usb))
}
/// I MAC delle schede di rete fisiche, PCI o USB.
fn elenca_mac() -> Vec<Mac> {
    let Some(insieme) = Insieme::presenti(&RETE) else { return Vec::new() };
    let schede: Vec<_> = insieme
        .dispositivi(128)
        .filter_map(|d| Some((d.chiave_driver()?.testo::<80>(larga!("NetCfgInstanceId"))?, ascii(d.id_hardware()?.first()?))))
        .collect();
    let di = |s: rete::Scheda| {
        let mac = s.mac.filter(an::mac_valido)?;
        let (ven, dev, usb) = chi_e(&schede.iter().find(|x| uguali(&x.0, &s.nome))?.1)?;
        Some(Mac { ven, dev, usb, mac })
    };
    rete::schede().into_iter().filter_map(di).take(MAC_MAX).collect()
}

fn impronta(prefisso: &str, dati: &[u8]) -> Option<Sha256> {
    let mut t = [prefisso.as_bytes(), dati].concat();
    let r = sha256(&t);
    azzera(&mut t);
    r
}
/// Testo ASCII di un descrittore di archiviazione, senza spazi ai lati.
fn testo(b: &[u8], dove: u32, massimo: usize) -> Vec<u8> {
    let b = b.get(dove as usize..).filter(|_| dove != 0).unwrap_or(&[]);
    let b = &b[b.iter().take_while(|&&c| c == b' ').count()..];
    let b = &b[..b.iter().position(|&c| c == 0).unwrap_or(b.len()).min(massimo)];
    let mut t: Vec<u8> = b.iter().map(|&c| if (0x20..=0x7E).contains(&c) { c } else { b'?' }).collect();
    while t.pop_if(|c| *c == b' ').is_some() {}
    t
}

/// Bus, modello, seriale (solo impronta) e contaore di ogni disco. Nessun diritto di lettura dei dati.
fn dischi(j: &mut Json) {
    const DESCRITTORE: usize = 40; // STORAGE_DEVICE_DESCRIPTOR
    for i in 0..DISCHI_MAX {
        let Some(d) = File::domande(&larghi(&scritto!(r"\\.\PhysicalDrive{i}"))) else { continue };
        let mut b = [0; 1024];
        let Some(n) = d.chiedi(Domanda::ProprietaDisco, &[0; 12], &mut b).filter(|&n| n >= DESCRITTORE) else { continue };
        let modello = testo(&b[..n], le32(&b[16..]), MODELLO_MAX);
        let mut seriale = testo(&b[..n], le32(&b[24..]), 63);
        let mut largo: Vec<u16> = seriale.iter().map(|&c| c.into()).collect();
        let prefisso = scritto!("disco:{}:", core::str::from_utf8(&modello).unwrap_or(""));
        j.og_voce(|j| {
            j.c("bus", le32(&b[28..]));
            j.c("modello", &modello[..]);
            j.c("seriale_sha256", if seriale.is_empty() { None } else { impronta(&prefisso, &seriale) });
            j.c("seriale_formato", formato_seriale(&largo));
            pezzi::contaore(j, &d);
        });
        azzera(&mut seriale);
        largo.fill(0);
        azzera(&mut b);
    }
}

pub fn scrivi(j: &mut Json, s: &mut Segnali) {
    let (pci, letto) = elenca_pci();
    let mac = elenca_mac();
    STATO.con(|st| {
        j.og("iommu", |j| {
            j.c("fuori_torneo", !torneo_aperto());
            j.c("letture", st.letture);
            j.c("letture_fallite", st.fallite);
            j.c("whea_non_letto", st.whea_fallite);
            j.c("hypervisor", st.hypervisor);
            j.c("unita", st.unita);
            j.c("unita_lette", st.unita_lette);
            j.c("errori_nuovi", st.nuovi);
            j.c("cancellati_senza_whea", st.senza_whea);
            j.c("eventi_amd_mossi", st.amd_mossi);
            j.li("sorgenti", |j| {
                for &(sid, volte) in &st.sorgenti {
                    let esiste = pci.iter().any(|p| p.bdf == sid);
                    s.se(letto && !esiste, "iommu_errore_da_id_inesistente");
                    j.og_voce(|j| {
                        j.c("sid", sid);
                        j.c("volte", volte);
                        j.c("dispositivo_presente", esiste);
                    });
                }
            });
        });
        s.se(st.senza_whea > 0, "iommu_errore_cancellato_senza_whea");
        s.se(st.nuovi > 0, "iommu_errori_nella_sessione");
    });
    j.og("identita", |j| {
        j.c("pci_letto", letto);
        j.li("dsn", |j| {
            let con_dsn = pci.iter().filter_map(|p| Some((p, p.dsn.filter(|d| !an::dsn_vuoto(d.0, d.1))?)));
            for (p, (basso, alto)) in con_dsn.take(DSN_MAX) {
                let prefisso = scritto!("dsn:{:04X}:{:04X}:", p.ven, p.dev);
                j.og_voce(|j| {
                    j.c("ven", p.ven);
                    j.c("dev", p.dev);
                    j.c("classe", p.classe);
                    j.c("sha256", impronta(&prefisso, &[basso.to_le_bytes(), alto.to_le_bytes()].concat()));
                    j.c("oui", an::dsn_oui(alto));
                    j.c("da_mac", mac.iter().any(|m| an::dsn_da_mac(basso, alto, &m.mac)));
                });
            }
        });
        j.li("mac", |j| {
            for m in &mac {
                let locale = an::mac_locale(&m.mac);
                s.se(locale, "identita_mac_locale");
                j.og_voce(|j| {
                    j.c("ven", m.ven);
                    j.c("dev", m.dev);
                    j.c("usb", m.usb);
                    j.c("sha256", impronta(&scritto!("mac:{:04X}:{:04X}:", m.ven, m.dev), &m.mac));
                    j.c("oui", an::mac_oui(&m.mac));
                    j.c("locale", locale);
                });
            }
        });
        j.li("dischi", dischi);
    });
}
