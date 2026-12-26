//! ac_driver/rust/servizio/src/eventi.rs
//! =====================================
//! Il registro dall'avvio tenuto dal driver (processi, immagini, moduli del kernel), letto a pagine e tenuto in memoria con un
//! tetto: i primi restano sempre, poi gli ultimi. I percorsi nel rapporto non hanno il nome dell'utente.
//! Funzioni coperte: D188
use crate::json::{Json, Larga, Og, Segnali};
use crate::win::protocollo::{EventiIn, EventiOut, Evento, Testa};
use crate::win::{driver, filo::Blocco, sistema, uguali};
use alloc::collections::VecDeque;
use alloc::vec::Vec;

const PRIMI: usize = 1024;
const ULTIMI: usize = 4096;
const PRIMI_RAPPORTO: usize = 500;
const ULTIMI_RAPPORTO: usize = 1000;
const PAGINE_MAX: usize = 64;

const ATTIVO: u32 = 0x01;
const PROCESSI: u32 = 0x02;
const IMMAGINI: u32 = 0x04;
const MODULI: u32 = 0x08;
const VOLUME: u32 = 0x10;
const SENZA_PERCORSO: u32 = 0x02;
const DEL_KERNEL: u32 = 0x04;

struct Registro {
    primi: Vec<Evento>,
    ultimi: VecDeque<Evento>,
    /// Usciti dalla coda degli ultimi.
    usciti: u64,
    prossimo: u32,
    /// Numeri d'ordine saltati: persi prima che li leggessimo.
    mancanti: u64,
    /// Bit del driver all'ultima lettura, `None` se non ha mai risposto.
    flags: Option<u32>,
    persi_driver: u32,
    saltate: u32,
    primo_ms: Option<u64>,
    /// Orologio del driver (100 ns) e ora di Windows (secondi Unix) alla stessa lettura.
    adesso: (u64, u64),
}
const VUOTO: Registro = Registro {
    primi: Vec::new(),
    ultimi: VecDeque::new(),
    usciti: 0,
    prossimo: 0,
    mancanti: 0,
    flags: None,
    persi_driver: 0,
    saltate: 0,
    primo_ms: None,
    adesso: (0, 0),
};
static REGISTRO: Blocco<Registro> = Blocco::nuovo(VUOTO);

impl Registro {
    fn aggiungi(&mut self, e: Evento) {
        if self.primi.len() < PRIMI {
            self.primi.push(e);
            return;
        }
        if self.ultimi.len() == ULTIMI {
            self.ultimi.pop_front();
            self.usciti += 1;
        }
        self.ultimi.push_back(e);
    }
    /// Una pagina; vero se ce n'è un'altra da chiedere.
    fn pagina(&mut self) -> bool {
        let chiesta = EventiIn { testa: Testa::di::<EventiIn>(), da: self.prossimo, riservato: 0 };
        let Some(p) = driver::leggi_con::<_, EventiOut>(&chiesta) else { return false };
        let Some(voci) = p.voci.get(..p.n as usize) else { return false };
        self.flags = Some(p.flags);
        self.persi_driver = p.persi;
        self.saltate = p.immagini_saltate;
        self.adesso = (p.adesso.v(), sistema::ora_unix());
        for e in voci {
            let Some(salto) = e.seq.checked_sub(self.prossimo) else { continue }; // già visto o fuori ordine
            self.mancanti += u64::from(salto);
            self.primo_ms.get_or_insert(e.tempo.v() / 10_000);
            self.aggiungi(*e);
            self.prossimo = e.seq.wrapping_add(1);
        }
        voci.len() == p.voci.len() && self.prossimo < p.prossimo
    }
}

pub fn aggiorna() {
    REGISTRO.con(|r| (0..PAGINE_MAX).all(|_| r.pagina()));
}
pub fn libera() {
    REGISTRO.con(|r| *r = VUOTO);
}

/// `\Users\nome\` diventa `\Users\*\`: nel rapporto non ci sono nomi di persone.
pub fn senza_utente(p: &[u16]) -> Vec<u16> {
    let utenti = larga!(r"\users\");
    let utenti = &utenti[..utenti.len() - 1];
    let mut r = Vec::with_capacity(p.len());
    let mut resto = crate::win::fino_a_zero(p).iter().copied().peekable();
    while let Some(c) = resto.next() {
        r.push(c);
        if c == u16::from(b'\\') && r.len() >= utenti.len() && uguali(&r[r.len() - utenti.len()..], utenti) {
            r.push(b'*'.into());
            while resto.next_if(|&c| c != u16::from(b'\\')).is_some() {}
        }
    }
    r
}

fn scrivi_evento(j: &mut Json, e: &Evento) {
    let tipo = match e.tipo {
        1 => "processo_creato",
        2 => "processo_chiuso",
        3 => "immagine",
        4 => "modulo_all_avvio",
        _ => "sconosciuto",
    };
    let mut percorso = senza_utente(&e.percorso[..127]);
    percorso.truncate(127);
    j.voce(Og(|j: &mut Json| {
        j.c("t_ms", e.tempo.v() / 10_000);
        j.c("tipo", tipo);
        j.c("pid", e.pid);
        j.c("padre", e.padre);
        j.c("dimensione", e.dimensione);
        j.c("kernel", e.flags & DEL_KERNEL != 0);
        j.c("percorso", (e.flags & SENZA_PERCORSO == 0).then_some(Larga(&percorso)));
    }));
}

/// La sezione `registro` del rapporto.
pub fn scrivi(j: &mut Json, s: &mut Segnali) {
    aggiorna();
    REGISTRO.con(|r| {
        let c_e = |bit: u32| r.flags.unwrap_or(0) & bit != 0;
        let primi = &r.primi[..r.primi.len().min(PRIMI_RAPPORTO)];
        let saltati = r.ultimi.len().saturating_sub(ULTIMI_RAPPORTO);
        let totale = (r.primi.len() + r.ultimi.len()) as u64 + r.usciti;
        let acceso_s = r.adesso.0 / 10_000_000;
        j.og("registro", |j| {
            j.c("attivo", c_e(ATTIVO));
            j.c("processi", c_e(PROCESSI));
            j.c("immagini", c_e(IMMAGINI));
            j.c("moduli_all_avvio", c_e(MODULI));
            j.c("volume_sistema", c_e(VOLUME));
            j.c("avvio_unix", (r.flags.is_some() && r.adesso.1 > acceso_s).then(|| r.adesso.1 - acceso_s));
            j.c("totale", totale);
            j.c("sovrascritti_driver", r.persi_driver);
            j.c("mancanti", r.mancanti);
            j.c("immagini_non_registrate", r.saltate);
            j.c("omessi_nel_rapporto", totale - (primi.len() + r.ultimi.len() - saltati) as u64);
            j.c("primo_evento_ms", r.primo_ms);
            j.li("eventi", |j| primi.iter().chain(r.ultimi.iter().skip(saltati)).for_each(|e| scrivi_evento(j, e)));
        });
        if r.flags.is_none() {
            s.metti("registro_non_letto");
            return;
        }
        if !c_e(ATTIVO) || !c_e(PROCESSI) || !c_e(IMMAGINI) {
            s.metti("registro_non_attivo");
        } else {
            s.se(!c_e(VOLUME), "registro_senza_volume_sistema");
        }
        s.se(r.persi_driver != 0 || r.mancanti != 0, "registro_eventi_persi");
        let tardi = r.primo_ms.is_none_or(|ms| ms > crate::nomi::AVVIO_ENTRO_S * 1000);
        s.se(tardi && crate::avvio::torneo_aperto(), "registro_non_dall_avvio");
    });
}
