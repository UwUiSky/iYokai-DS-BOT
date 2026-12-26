//! ac_driver/rust/servizio/src/input.rs
//! ====================================
//! Dispositivi USB e HID che possono fingere mouse, tastiera o controller: descrittori letti dall'hub, capacità HID e confronto con
//! l'elenco firmato. Tempi e movimento li misura il Desktop (INPUT): segnale debole (D164). Mai i tasti, mai testo. Il numero di
//! serie esce solo come SHA-256 con VID e PID.
//! Funzioni coperte: D197
use crate::avvio::torneo_aperto;
use crate::elenco::{Elenco, Stato};
use crate::json::{Json, Segnali, bit};
use crate::win::cripto::{Sha256, sha256};
use crate::win::dispositivi::{Dispositivo, INTERFACCIA_HID, INTERFACCIA_HUB, INTERFACCIA_USB, Insieme};
use crate::win::domande::Domanda;
use crate::win::file::File;
use crate::win::filo::{Blocco, Evento};
use crate::win::{ascii, azzera};
use alloc::vec::Vec;
use iyac_analisi::input::{self as an, CONFIGURAZIONE_MAX, Classe, formato_seriale};
use iyac_analisi::movimento::{self as mv, Registrato, Statistiche};
use iyac_analisi::testi::{FNV_BASE, contiene, fnv, inizia_con, le16, le32};

const GIRO_MS: u32 = 60_000;
/// Dispositivi USB tenuti e dispositivi visti dal Desktop.
const VOCI_MAX: usize = 32;
const ATTIVI_MAX: usize = 16;
const STRINGA_MAX: usize = 127;
/// Movimenti senza dispositivo: un programma che usa SendInput.
const INIETTATO_MIN: u32 = 50;
/// Rapporti in un giro perché un dispositivo conti come attivo.
const ATTIVO_MIN: u32 = 200;
const HUB: u8 = 9;

struct Voce {
    d: an::Dispositivo,
    /// FNV-1a dell'ID d'istanza USB in maiuscolo.
    id: u32,
    stringhe: u32,
    seriale: Option<Sha256>,
    formato: u32,
    /// In quanti giri si è visto.
    volte: u32,
}
struct Attivo {
    r: Registrato,
    somma_media: u64,
    giri: u32,
}
struct Visti {
    letto: bool,
    giri: u32,
    rifiutati: u32,
    voci: Vec<Voce>,
    attivi: Vec<Attivo>,
    mouse_max: u32,
    controller_max: u32,
    mouse_e_controller: u32,
}
const NUOVO: Visti = Visti {
    letto: false,
    giri: 0,
    rifiutati: 0,
    voci: Vec::new(),
    attivi: Vec::new(),
    mouse_max: 0,
    controller_max: 0,
    mouse_e_controller: 0,
};
static STATO: Blocco<Visti> = Blocco::nuovo(NUOVO);

fn impronta_id(id: &[u16]) -> u32 {
    let maiuscola = |c: u16| if (0x61..=0x7A).contains(&c) { c - 32 } else { c };
    id.iter().fold(FNV_BASE, |h, &c| fnv(h, &maiuscola(c).to_le_bytes()))
}

/// Una porta di un hub USB.
struct Porta {
    hub: File,
    numero: u32,
}
impl Porta {
    /// GET_DESCRIPTOR: `tipo` e indice, al massimo `massimo` byte. Vuoto se fallisce.
    fn descrittore(&self, tipo: u8, indice: u8, lingua: u16, massimo: usize) -> Vec<u8> {
        const TESTA: usize = 12; // USB_DESCRIPTOR_REQUEST
        let mut q = alloc::vec![0; TESTA + massimo];
        q[..4].copy_from_slice(&self.numero.to_le_bytes());
        q[4..8].copy_from_slice(&[0x80, 0x06, indice, tipo]);
        q[8..10].copy_from_slice(&lingua.to_le_bytes());
        q[10..12].copy_from_slice(&(massimo as u16).to_le_bytes());
        let mut r = alloc::vec![0; q.len()];
        let n = self.hub.chiedi(Domanda::DescrittoreUsb, &q, &mut r).unwrap_or(0);
        r.truncate(n);
        r.drain(..TESTA.min(n));
        r
    }
    /// Una stringa in inglese, senza spazi in fondo. Vuota se non c'è.
    fn stringa(&self, indice: u8) -> Vec<u16> {
        if indice == 0 {
            return Vec::new();
        }
        let b = self.descrittore(3, indice, 0x0409, 255);
        let lunga = b.first().map_or(0, |&n| usize::from(n));
        if lunga < 2 || lunga > b.len() || b[1] != 3 {
            return Vec::new();
        }
        let mut t: Vec<u16> = b[2..lunga].as_chunks::<2>().0.iter().map(|&c| u16::from_le_bytes(c)).take(STRINGA_MAX).collect();
        while t.pop_if(|c| matches!(*c, 0 | 0x20)).is_some() {}
        t
    }
    fn configurazione(&self, d: &mut an::Dispositivo) {
        let testa = self.descrittore(2, 0, 0, 9);
        if testa.len() >= 9 {
            let totale = le16(&testa[2..]) as usize;
            if (9..=CONFIGURAZIONE_MAX).contains(&totale) {
                d.leggi_configurazione(&self.descrittore(2, 0, 0, totale));
            }
        }
    }
}

impl Voce {
    fn leggi(d: &Dispositivo, id: u32) -> Self {
        let mut v = Self { d: an::Dispositivo::default(), id, stringhe: 0, seriale: None, formato: 0, volte: 1 };
        v.usb(d);
        v
    }
    fn usb(&mut self, dispositivo: &Dispositivo) -> Option<()> {
        let numero = dispositivo.indirizzo().filter(|&n| n != 0)?;
        let hub = File::hub(&dispositivo.nodo().padre()?.interfaccia(&INTERFACCIA_HUB)?)?;
        let p = Porta { hub, numero };
        // USB_NODE_CONNECTION_INFORMATION_EX: porta, descrittore del dispositivo, velocità, stato, poi fino a 30 endpoint.
        let mut q = [0; 35 + 11 * 30];
        q[..4].copy_from_slice(&numero.to_le_bytes());
        let mut r = q;
        const COLLEGATO: u32 = 1;
        p.hub.chiedi(Domanda::PortaUsb, &q, &mut r).filter(|&n| n >= 35 && le32(&r[31..]) == COLLEGATO)?;
        let dd = &r[4..22];
        let d = &mut self.d;
        (d.vid, d.pid, d.bcd) = (le16(&dd[8..]), le16(&dd[10..]), le16(&dd[12..]));
        d.classe = Classe(dd[4], dd[5], dd[6]);
        d.velocita = r[23].into();
        p.configurazione(d);
        let [produttore, prodotto, mut seriale] = [dd[14], dd[15], dd[16]].map(|i| p.stringa(i));
        let somma = |h, t: &[u16]| t.iter().fold(h, |h, c| fnv(h, &c.to_le_bytes()));
        self.stringhe = somma(fnv(somma(FNV_BASE, &produttore), b"|"), &prodotto);
        (d.ha_produttore, d.ha_prodotto, d.ha_seriale) = (!produttore.is_empty(), !prodotto.is_empty(), !seriale.is_empty());
        self.formato = formato_seriale(&seriale);
        if d.ha_seriale {
            let mut t = scritto!("{:04X}:{:04X}:", d.vid, d.pid).into_bytes();
            t.extend(seriale.iter().flat_map(|c| c.to_le_bytes()));
            self.seriale = sha256(&t);
            azzera(&mut t);
            seriale.fill(0);
        }
        Some(())
    }
}

impl Visti {
    /// Un giro dell'elenco USB: i nuovi si aggiungono, quelli già visti contano una volta in più.
    fn elenca(&mut self) {
        let Some(insieme) = Insieme::interfacce(&INTERFACCIA_USB) else { return };
        self.letto = true;
        let prima = self.voci.len();
        for d in insieme.dispositivi(512) {
            let Some(id) = d.nodo().istanza().map(|i| impronta_id(&i)) else { continue };
            if let Some(v) = self.voci.iter_mut().find(|v| v.id == id) {
                v.volte += 1;
            } else if self.voci.len() < VOCI_MAX {
                let v = Voce::leggi(&d, id);
                if v.d.classe.0 != HUB {
                    self.voci.push(v);
                }
            }
        }
        if self.voci.len() > prima {
            self.capacita_hid();
        }
    }
    /// Le capacità HID di ogni interfaccia, attaccate al dispositivo USB che la contiene.
    fn capacita_hid(&mut self) {
        let Some(insieme) = Insieme::interfacce(&INTERFACCIA_HID) else { return };
        for (d, percorso) in insieme.percorsi(&INTERFACCIA_HID, 256) {
            // Si sale dal nodo HID fino al dispositivo USB intero (USB\VID_..., senza &MI_).
            let mut nodo = d.nodo();
            let usb = (0..4).find_map(|_| {
                nodo = nodo.padre()?;
                let id = nodo.istanza()?;
                let a = ascii(&id);
                (inizia_con(&a, b"USB\\VID_") && !contiene(&a, b"&MI_")).then(|| impronta_id(&id))
            });
            let Some(v) = self.voci.iter_mut().find(|v| usb == Some(v.id)) else { continue };
            if let Some(h) = File::domande(&percorso).and_then(|f| f.hid()) {
                v.d.aggiungi_hid(h);
            }
        }
    }
    /// Somma un giro del Desktop ai dispositivi già visti.
    fn unisci(&mut self, giro: &mv::Risultato) {
        let (mut mouse, mut controller) = (0, 0);
        for r in giro.dispositivi() {
            let s = r.s;
            if s.rapporti >= ATTIVO_MIN && r.id != 0 {
                mouse += u32::from(!r.gamepad && s.movimenti >= ATTIVO_MIN);
                controller += u32::from(r.gamepad);
            }
            let gia = self.attivi.iter().position(|a| a.r.id == r.id && a.r.gamepad == r.gamepad);
            let i = gia.unwrap_or(self.attivi.len());
            if i == ATTIVI_MAX {
                continue;
            }
            if gia.is_none() {
                self.attivi.push(Attivo { r: Registrato { s: Statistiche::default(), ..r }, somma_media: 0, giri: 0 });
            }
            self.attivi[i].somma(&s);
        }
        self.giri += 1;
        self.mouse_max = self.mouse_max.max(mouse);
        self.controller_max = self.controller_max.max(controller);
        self.mouse_e_controller += u32::from(mouse > 0 && controller > 0);
    }
    /// Periodo dell'endpoint del dispositivo USB con questo VID:PID, il più corto se ce n'è più di uno.
    fn periodo(&self, vid: u16, pid: u16) -> u32 {
        let uguali = self.voci.iter().filter(|v| v.d.vid == vid.into() && v.d.pid == pid.into());
        uguali.map(|v| v.d.periodo_endpoint_us()).filter(|&p| p != 0).min().unwrap_or(0)
    }
}
impl Attivo {
    fn somma(&mut self, s: &Statistiche) {
        let t = &mut self.r.s;
        self.giri += 1;
        t.rapporti = t.rapporti.wrapping_add(s.rapporti);
        t.intervalli = t.intervalli.wrapping_add(s.intervalli);
        self.somma_media += u64::from(s.media_us) * u64::from(s.intervalli);
        t.media_us = self.somma_media.checked_div(t.intervalli.into()).unwrap_or(0) as u32;
        t.cv_x1000 = t.cv_x1000.max(s.cv_x1000); // il giro meno regolare: «fisso» deve valere sempre
        if s.min_us != 0 && (t.min_us == 0 || s.min_us < t.min_us) {
            t.min_us = s.min_us;
        }
        for (a, b) in [
            (&mut t.tratti, s.tratti),
            (&mut t.lineari, s.lineari),
            (&mut t.acc_costante, s.acc_costante),
            (&mut t.scatti, s.scatti),
            (&mut t.inversioni, s.inversioni),
            (&mut t.uguali, s.uguali),
            (&mut t.movimenti, s.movimenti),
        ] {
            *a = a.wrapping_add(b);
        }
    }
}

/// Fuori dal torneo non si guarda nulla.
pub fn segui(ferma: &Evento) {
    while ferma.passa(GIRO_MS) {
        if torneo_aperto() {
            STATO.con(Visti::elenca);
        }
    }
    STATO.con(|s| *s = NUOVO); // fine della sessione: si dimentica tutto
}
/// Un giro misurato dal Desktop: solo a torneo aperto e solo con la forma giusta.
pub fn dal_desktop(b: &[u8]) -> bool {
    if !torneo_aperto() {
        return false;
    }
    let r = mv::risultato(b);
    STATO.con(|s| match &r {
        Some(r) => s.unisci(r),
        None => s.rifiutati += 1,
    });
    r.is_some()
}

/// VID:PID nella lista `inp` e VID nella lista `inc` dell'elenco firmato.
fn noti(e: &Elenco, vid: u32, pid: u32) -> (bool, bool) {
    let ok = e.stato == Stato::Ok;
    let id = e.input.iter().any(|&(v, p)| u32::from(v) == vid && u32::from(p) == pid);
    (ok && id, ok && e.chip.iter().any(|&v| u32::from(v) == vid))
}
fn metti(s: &mut Segnali, maschera: u32, nomi: &[(u32, &'static str)]) {
    nomi.iter().for_each(|n| s.se(maschera & n.0 != 0, n.1));
}

pub fn scrivi(j: &mut Json, e: &Elenco, s: &mut Segnali) {
    STATO.con(|st| {
        st.elenca(); // anche fuori dal giro: i dispositivi di adesso
        let st = &*st;
        j.og("input", |j| {
            j.c("letto", st.letto);
            j.c("fuori_torneo", !torneo_aperto());
            j.c("giri", st.giri);
            j.c("giri_falliti", st.rifiutati);
            j.c("rifiutati", st.rifiutati);
            j.c("mouse_attivi_max", st.mouse_max);
            j.c("controller_attivi_max", st.controller_max);
            j.c("giri_mouse_e_controller", st.mouse_e_controller);
            j.li("dispositivi", |j| st.voci.iter().for_each(|v| v.scrivi(j, e, s)));
            j.li("attivi", |j| {
                for a in &st.attivi {
                    s.se(a.r.id == 0 && !a.r.gamepad && a.r.s.movimenti >= INIETTATO_MIN, "input_movimento_iniettato");
                    a.scrivi(j, st.periodo(a.r.vid, a.r.pid), s);
                }
            });
        });
        s.se(!st.letto, "input_non_letto");
        s.se(st.mouse_max >= 2, "input_piu_mouse_attivi");
        s.se(st.mouse_e_controller > 0, "input_mouse_e_controller_attivi");
        s.se(st.rifiutati > 0, "input_dati_desktop_non_validi");
    });
}
impl Voce {
    fn scrivi(&self, j: &mut Json, e: &Elenco, s: &mut Segnali) {
        let d = &self.d;
        let (id, chip) = noti(e, d.vid, d.pid);
        let maschera = d.segnali(id, chip);
        metti(s, maschera, &an::NOMI);
        j.og_voce(|j| {
            j.c("vid", d.vid);
            j.c("pid", d.pid);
            j.c("bcd", d.bcd);
            j.c("velocita", d.velocita);
            j.c("tipo", d.tipo());
            j.c("interfacce", d.interfacce().len());
            j.c("hid", d.hid().len());
            j.c("descrittore_letto", d.descrittore_letto);
            j.c("impronta", d.impronta());
            j.c("impronta_stringhe", self.stringhe);
            j.c("seriale_sha256", self.seriale);
            j.c("seriale_formato", self.formato);
            j.c("periodo_us", d.periodo_endpoint_us());
            j.c("volte", self.volte);
            j.c("segnali", bit(maschera, &an::NOMI));
        });
    }
}
impl Attivo {
    fn scrivi(&self, j: &mut Json, periodo: u32, s: &mut Segnali) {
        let (r, t) = (&self.r, &self.r.s);
        let maschera = t.segnali(periodo);
        metti(s, maschera, &mv::NOMI);
        j.og_voce(|j| {
            j.c("vid", r.vid);
            j.c("pid", r.pid);
            j.c("tipo", if r.gamepad { 2u32 } else { 1 });
            j.c("giri", self.giri);
            j.c("rapporti", t.rapporti);
            j.c("intervalli", t.intervalli);
            j.c("media_us", t.media_us);
            j.c("cv_x1000", t.cv_x1000);
            j.c("min_us", t.min_us);
            j.c("tratti", t.tratti);
            j.c("lineari", t.lineari);
            j.c("acc_costante", t.acc_costante);
            j.c("scatti", t.scatti);
            j.c("inversioni", t.inversioni);
            j.c("uguali", t.uguali);
            j.c("segnali", bit(maschera, &mv::NOMI));
        });
    }
}
