//! ac_driver/rust/analisi/src/input.rs
//! ===================================
//! Dispositivi di input: forma dei descrittori USB e HID, segnali e impronta. Mai i tasti premuti, mai testo.
//! Fa il lavoro della prima parte di `servizio/input_analisi.c` (tempi e movimento: `movimento.rs`).
//! Funzioni coperte: SPEC D.18, D197, D237

use crate::testi::{FNV_BASE, fnv, le16};

pub const INTERFACCE_MAX: usize = 16;
pub const HID_MAX: usize = 8;
pub const CONFIGURAZIONE_MAX: usize = 4096;

pub const T_MOUSE: u32 = 0x01;
pub const T_TASTIERA: u32 = 0x02;
pub const T_GAMEPAD: u32 = 0x04;
/// CDC ACM o dati CDC.
pub const T_SERIALE: u32 = 0x08;
/// CDC ECM, NCM, MBIM e RNDIS.
pub const T_RETE: u32 = 0x10;
pub const T_ARCHIVIO: u32 = 0x20;
pub const T_PRODUTTORE: u32 = 0x40;

/// Classe, sottoclasse e protocollo USB.
#[derive(Clone, Copy, Default, PartialEq, Eq)]
pub struct Classe(pub u8, pub u8, pub u8);

#[derive(Clone, Copy, Default)]
pub struct Interfaccia {
    pub classe: Classe,
    pub endpoint: u32,
    /// `bInterval` e `wMaxPacketSize` dell'endpoint interrupt IN più veloce, 0 se non c'è.
    pub intervallo: u8,
    pub pacchetto: u32,
}

/// Collezione principale (HidP_GetCaps).
#[derive(Clone, Copy, Default)]
pub struct Hid {
    pub pagina: u32,
    pub uso: u32,
    pub lunghezza: u32,
    pub pulsanti: u32,
    pub valori: u32,
    pub nodi: u32,
}

#[derive(Clone, Copy, Default)]
pub struct Dispositivo {
    pub vid: u32,
    pub pid: u32,
    pub bcd: u32,
    pub classe: Classe,
    /// 0 bassa, 1 piena, 2 alta, 3 super (come USB_DEVICE_SPEED).
    pub velocita: u32,
    pub descrittore_letto: bool,
    interfacce: [Interfaccia; INTERFACCE_MAX],
    n_interfacce: usize,
    hid: [Hid; HID_MAX],
    n_hid: usize,
    /// Stringa dichiarata e non vuota.
    pub ha_produttore: bool,
    pub ha_prodotto: bool,
    pub ha_seriale: bool,
}

impl Dispositivo {
    pub fn interfacce(&self) -> &[Interfaccia] {
        &self.interfacce[..self.n_interfacce]
    }
    pub fn hid(&self) -> &[Hid] {
        &self.hid[..self.n_hid]
    }
    pub fn aggiungi_hid(&mut self, h: Hid) {
        if let Some(posto) = self.hid.get_mut(self.n_hid) {
            *posto = h;
            self.n_hid += 1
        }
    }

    /// Il descrittore di configurazione: interfacce con impostazione alternativa 0 e i loro endpoint. `false` se è rotto.
    pub fn leggi_configurazione(&mut self, cfg: &[u8]) -> bool {
        self.n_interfacce = 0;
        self.descrittore_letto = self.descrittori(cfg).is_some();
        self.descrittore_letto
    }

    fn descrittori(&mut self, cfg: &[u8]) -> Option<()> {
        if !(9..=CONFIGURAZIONE_MAX).contains(&cfg.len()) || cfg[0] < 9 || cfg[1] != 2 {
            return None;
        }
        let totale = le16(&cfg[2..]) as usize;
        let mut resto = cfg.get(..totale).filter(|c| c.len() >= 9)?.get(usize::from(cfg[0])..).unwrap_or_default();
        let mut corrente = None; // interfaccia a cui vanno gli endpoint; nessuna per le impostazioni alternative
        while resto.len() >= 2 {
            let (d, dopo) = resto.split_at_checked(usize::from(resto[0])).filter(|d| d.0.len() >= 2)?;
            resto = dopo;
            match (d[1], d.len()) {
                (4, 9..) => {
                    corrente = (d[3] == 0 && self.n_interfacce < INTERFACCE_MAX).then_some(self.n_interfacce);
                    if let Some(i) = corrente {
                        self.interfacce[i] = Interfaccia { classe: Classe(d[5], d[6], d[7]), ..Interfaccia::default() };
                        self.n_interfacce += 1;
                    }
                }
                (5, 7..) => {
                    let Some(i) = corrente.map(|i: usize| &mut self.interfacce[i]) else { continue };
                    i.endpoint += 1;
                    let interrupt_in = d[3] & 3 == 3 && d[2] & 0x80 != 0;
                    if interrupt_in && d[6] != 0 && (i.intervallo == 0 || d[6] < i.intervallo) {
                        i.intervallo = d[6];
                        i.pacchetto = le16(&d[4..]) & 0x7FF;
                    }
                }
                _ => {}
            }
        }
        Some(())
    }

    pub fn tipo(&self) -> u32 {
        let mut t = if self.classe.0 == 2 { T_SERIALE } else { 0 };
        for h in self.hid().iter().filter(|h| h.pagina == 1) {
            t |= match h.uso {
                1 | 2 => T_MOUSE,
                6 | 7 => T_TASTIERA,
                4 | 5 => T_GAMEPAD,
                _ => 0,
            }
        }
        for i in self.interfacce() {
            t |= match i.classe {
                Classe(0x03, 1, 2) => T_MOUSE,
                Classe(0x03, 1, 1) => T_TASTIERA,
                Classe(0x02, 0x06 | 0x0D | 0x0E, _) | Classe(0xE0, 1, 3) | Classe(0xEF, 4, 1) => T_RETE,
                Classe(0x02 | 0x0A, ..) => T_SERIALE,
                Classe(0x08, ..) => T_ARCHIVIO,
                Classe(0xFF, ..) => T_PRODUTTORE,
                _ => 0,
            }
        }
        if t & T_RETE != 0 { t & !T_SERIALE } else { t } // la parte dati di ECM/NCM non è una porta seriale
    }

    /// Impronta della forma: il server la confronta con la maggioranza dello stesso VID:PID. La versione del firmware non entra.
    pub fn impronta(&self) -> u32 {
        let sei = |h: u32, v: [u32; 6]| v.iter().fold(h, |h, n| fnv(h, &n.to_le_bytes()));
        let classe = |c: Classe| [c.0, c.1, c.2].map(u32::from);
        let [a, b, c] = classe(self.classe);
        let mut h = sei(FNV_BASE, [a, b, c, self.n_interfacce as u32, self.n_hid as u32, self.velocita]);
        for i in self.interfacce() {
            let [a, b, c] = classe(i.classe);
            h = sei(h, [a, b, c, i.endpoint, i.intervallo.into(), i.pacchetto]);
        }
        self.hid().iter().fold(h, |h, x| sei(h, [x.pagina, x.uso, x.lunghezza, x.pulsanti, x.valori, x.nodi]))
    }

    /// Periodo minimo tra due rapporti permesso dall'endpoint, in microsecondi (0 se non si sa).
    pub fn periodo_endpoint_us(&self) -> u32 {
        let hid = self.interfacce().iter().filter(|i| i.classe.0 == 3 && i.intervallo != 0);
        hid.map(|i| {
            let b = u32::from(i.intervallo);
            // Dall'alta velocità: 2^(b-1) microframe da 125 µs. Prima: millisecondi.
            if self.velocita >= 2 { 125 << (b.min(16) - 1) } else { b * 1000 }
        })
        .min()
        .unwrap_or(0)
    }

    /// Segnali `S_*`. `id_noto`: VID:PID nella lista `inp` dell'elenco firmato; `chip_noto`: VID nella lista `inc`.
    pub fn segnali(&self, id_noto: bool, chip_noto: bool) -> u32 {
        let t = self.tipo();
        let se = |vero: bool, bit: u32| if vero { bit } else { 0 };
        let noto = se(id_noto, S_ID_NOTO);
        if t & (T_MOUSE | T_TASTIERA) == 0 {
            return noto;
        }
        let mouse = self.hid().iter().filter(|h| (h.pagina, h.uso) == (1, 2)).count();
        noto | se(chip_noto, S_CHIP_PROGRAMMABILE)
            | se(t & T_SERIALE != 0, S_COMPOSTO_SERIALE)
            | se(t & T_RETE != 0, S_COMPOSTO_RETE)
            | se(t & T_ARCHIVIO != 0, S_COMPOSTO_ARCHIVIO)
            | se(!self.ha_produttore && !self.ha_prodotto, S_STRINGHE_VUOTE)
            | se(mouse >= 2, S_HID_DOPPIO)
    }
}

pub const S_ID_NOTO: u32 = 0x01;
/// Mouse o tastiera fatti con un chip programmabile noto.
pub const S_CHIP_PROGRAMMABILE: u32 = 0x02;
pub const S_COMPOSTO_SERIALE: u32 = 0x04;
pub const S_COMPOSTO_RETE: u32 = 0x08;
pub const S_COMPOSTO_ARCHIVIO: u32 = 0x10;
pub const S_STRINGHE_VUOTE: u32 = 0x20;
/// Due mouse nello stesso dispositivo: tipico di chi passa il mouse vero e ne aggiunge uno comandato.
pub const S_HID_DOPPIO: u32 = 0x40;

pub const NOMI: [(u32, &str); 7] = [
    (S_ID_NOTO, "input_id_noto"),
    (S_CHIP_PROGRAMMABILE, "input_chip_programmabile"),
    (S_COMPOSTO_SERIALE, "input_composto_seriale"),
    (S_COMPOSTO_RETE, "input_composto_rete"),
    (S_COMPOSTO_ARCHIVIO, "input_composto_archivio"),
    (S_STRINGHE_VUOTE, "input_stringhe_vuote"),
    (S_HID_DOPPIO, "input_mouse_doppio"),
];

/// Formato di un numero di serie: 0 assente, 1 solo cifre, 2 esadecimale, 3 lettere e cifre, 4 altro.
pub fn formato_seriale(testo: &[u16]) -> u32 {
    let tutti = |f: fn(&u8) -> bool| testo.iter().all(|&c| u8::try_from(c).is_ok_and(|c| f(&c)));
    match testo {
        [] => 0,
        _ if tutti(u8::is_ascii_digit) => 1,
        _ if tutti(u8::is_ascii_hexdigit) => 2,
        _ if tutti(u8::is_ascii_alphanumeric) => 3,
        _ => 4,
    }
}
