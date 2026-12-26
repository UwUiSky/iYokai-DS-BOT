//! ac_driver/rust/analisi/src/movimento.rs
//! =======================================
//! Tempi e movimento dei rapporti di mouse e controller. Solo conteggi: niente sequenze di movimenti, niente pulsanti, mai la
//! tastiera. Fa il lavoro della seconda parte di `servizio/input_analisi.c`.
//! Funzioni coperte: SPEC D.18, D197, D237

use crate::testi::le32;

/// Oltre questa pausa l'intervallo non conta.
const PAUSA_US: u64 = 100_000;
/// Oltre questa pausa il tratto finisce.
const TRATTO_PAUSA_US: u64 = 30_000;
const TRATTO_MIN: u32 = 20;
const TRATTO_PERCORSO: f64 = 50.0;
/// Corda diviso percorso.
const LINEARE_MIN: f64 = 0.998;
/// Deviazione dell'accelerazione diviso velocità media.
const ACC_RELATIVA: f64 = 0.05;
/// Conteggi di un rapporto isolato, e quante volte è più grande dei vicini.
const SCATTO_MIN: i32 = 40;
const SCATTO_VOLTE: i32 = 8;
/// Conteggi prima e dopo un'inversione in un millisecondo.
const INVERSIONE_MIN: i32 = 20;
const INVERSIONE_US: u64 = 1500;
/// Rapporti identici di fila, e il passo minimo perché contino.
const UGUALI_MIN: u32 = 12;
const UGUALI_PASSO: i32 = 3;
const PASSO_ASSURDO: i32 = 100_000;

/// Radice quadrata con il metodo di Newton: senza libreria standard non c'è `sqrt`.
fn radice(x: f64) -> f64 {
    if x <= 0.0 {
        return 0.0;
    }
    let mut r = if x >= 1.0 { x } else { 1.0 };
    for _ in 0..64 {
        let n = 0.5 * (r + x / r);
        if n >= r {
            break;
        }
        r = n
    }
    r
}

/// Un rapporto con movimento: istante e spostamento.
#[derive(Clone, Copy)]
struct Passo {
    us: u64,
    dx: i32,
    dy: i32,
}
impl Passo {
    fn modulo(self) -> i32 {
        let (x, y) = (f64::from(self.dx), f64::from(self.dy));
        (radice(x * x + y * y) + 0.5) as i32
    }
}

#[derive(Clone, Copy, Default)]
struct Tratto {
    n: u32,
    sx: i64,
    sy: i64,
    percorso: f64,
    v_prima: f64,
    accelerazioni: u32,
    somma_a: f64,
    somma_a2: f64,
    uguale_a: (i32, i32),
    uguali: u32,
}

/// Ciò che si manda: conteggi e medie.
#[derive(Clone, Copy, Default)]
pub struct Statistiche {
    pub rapporti: u32,
    pub intervalli: u32,
    pub media_us: u32,
    /// Coefficiente di variazione degli intervalli, per mille.
    pub cv_x1000: u32,
    pub min_us: u32,
    pub tratti: u32,
    pub lineari: u32,
    pub acc_costante: u32,
    pub scatti: u32,
    pub inversioni: u32,
    pub uguali: u32,
    pub movimenti: u32,
}

#[derive(Clone, Copy, Default)]
pub struct Movimento {
    ultimo_us: Option<u64>,
    somma_int: f64,
    somma_int2: f64,
    /// Gli ultimi due rapporti con movimento.
    prima: Option<Passo>,
    ancora_prima: Option<Passo>,
    tratto: Tratto,
    s: Statistiche,
}

impl Movimento {
    pub fn aggiungi(&mut self, us: u64, dx: i32, dy: i32) {
        // Se l'orologio torna indietro si tiene l'ultimo istante e l'intervallo non conta.
        if let Some(dt) = self.ultimo_us.and_then(|u| us.checked_sub(u)).filter(|&dt| dt <= PAUSA_US) {
            self.s.intervalli += 1;
            self.somma_int += dt as f64;
            self.somma_int2 += dt as f64 * dt as f64;
            if self.s.min_us == 0 || (dt > 0 && dt < self.s.min_us.into()) {
                self.s.min_us = dt.max(1) as u32
            }
        }
        let us = us.max(self.ultimo_us.unwrap_or(0));
        self.ultimo_us = Some(us);
        self.s.rapporti += 1;
        let assurdo = |v: i32| !(-PASSO_ASSURDO..=PASSO_ASSURDO).contains(&v);
        if (dx, dy) == (0, 0) || assurdo(dx) || assurdo(dy) {
            return;
        }
        self.s.movimenti += 1;
        let passo = Passo { us, dx, dy };
        self.giudica_mezzo(Some(passo));
        if self.prima.is_some_and(|p| us - p.us > TRATTO_PAUSA_US) {
            self.chiudi_tratto()
        }
        self.allunga(passo);
        self.ancora_prima = self.prima.replace(passo);
    }

    /// Fine della registrazione: giudica ciò che era in sospeso.
    pub fn chiudi(&mut self) -> Statistiche {
        self.giudica_mezzo(None);
        (self.prima, self.ancora_prima) = (None, None);
        self.chiudi_tratto();
        self.statistiche()
    }

    /// Ciò che si è contato finora.
    pub fn statistiche(&self) -> Statistiche {
        Statistiche { media_us: self.media_us(), cv_x1000: self.cv_x1000(), ..self.s }
    }

    /// Giudica l'ultimo rapporto, ora che si conosce quello dopo.
    fn giudica_mezzo(&mut self, dopo: Option<Passo>) {
        let Some(mezzo) = self.prima else { return };
        let a = mezzo.modulo();
        let prima = self.ancora_prima.filter(|p| mezzo.us - p.us <= TRATTO_PAUSA_US).map_or(0, Passo::modulo);
        let seguente = dopo.filter(|d| d.us - mezzo.us <= TRATTO_PAUSA_US).map_or(0, Passo::modulo);
        if a >= SCATTO_MIN && a >= SCATTO_VOLTE * prima.max(seguente).max(1) {
            self.s.scatti += 1
        }
        // Verso opposto, entrambi veloci, quasi nello stesso istante.
        if let Some(d) = dopo.filter(|d| d.us - mezzo.us <= INVERSIONE_US)
            && a >= INVERSIONE_MIN
            && d.modulo() >= INVERSIONE_MIN
            && i64::from(mezzo.dx) * i64::from(d.dx) + i64::from(mezzo.dy) * i64::from(d.dy) < 0
        {
            self.s.inversioni += 1
        }
    }

    fn allunga(&mut self, p: Passo) {
        let (v, t) = (p.modulo(), &mut self.tratto);
        if t.n > 0 {
            let a = f64::from(v) - t.v_prima;
            t.somma_a += a;
            t.somma_a2 += a * a;
            t.accelerazioni += 1;
        }
        t.v_prima = v.into();
        t.percorso += f64::from(v);
        t.sx += i64::from(p.dx);
        t.sy += i64::from(p.dy);
        t.n += 1;
        if (p.dx, p.dy) == t.uguale_a && v >= UGUALI_PASSO {
            t.uguali += 1
        } else {
            self.s.uguali += u32::from(t.uguali >= UGUALI_MIN);
            t.uguali = 1;
            t.uguale_a = (p.dx, p.dy);
        }
    }

    fn chiudi_tratto(&mut self) {
        let t = core::mem::take(&mut self.tratto);
        self.s.uguali += u32::from(t.uguali >= UGUALI_MIN);
        if t.n < TRATTO_MIN || t.percorso < TRATTO_PERCORSO {
            return;
        }
        let (x, y) = (t.sx as f64, t.sy as f64);
        self.s.tratti += 1;
        self.s.lineari += u32::from(radice(x * x + y * y) / t.percorso >= LINEARE_MIN);
        let media = t.percorso / f64::from(t.n);
        if t.accelerazioni >= 2 && media >= 2.0 {
            let n = f64::from(t.accelerazioni);
            let ma = t.somma_a / n;
            let varianza = t.somma_a2 / n - ma * ma;
            self.s.acc_costante += u32::from(radice(varianza) <= ACC_RELATIVA * media);
        }
    }

    fn media_us(&self) -> u32 {
        if self.s.intervalli == 0 { 0 } else { (self.somma_int / f64::from(self.s.intervalli) + 0.5) as u32 }
    }

    fn cv_x1000(&self) -> u32 {
        let n = f64::from(self.s.intervalli);
        if self.s.intervalli < 2 || self.somma_int <= 0.0 {
            return 0;
        }
        let media = self.somma_int / n;
        let cv = radice(self.somma_int2 / n - media * media) / media * 1000.0;
        if cv > 1_000_000.0 { 1_000_000 } else { (cv + 0.5) as u32 }
    }
}

/// Il risultato del Desktop (comando INPUT): registra con Raw Input solo mouse e controller, per qualche secondo.
pub const RISULTATO_BYTE: usize = 20 + 64 * DISPOSITIVI_MAX;
pub const DISPOSITIVI_MAX: usize = 8;
const MAGIA: u32 = 0x314E_4941; // "AIN1"
const DURATA_MAX_MS: u32 = 120_000;
/// Più di 16 kHz per due minuti: non è un dispositivo.
const RAPPORTI_MAX: u32 = 2_000_000;

pub struct Registrato {
    pub vid: u16,
    pub pid: u16,
    /// FNV-1a dell'ID d'istanza HID in maiuscolo.
    pub id: u32,
    pub gamepad: bool,
    pub s: Statistiche,
}

pub struct Risultato<'a> {
    b: &'a [u8],
    pub durata_ms: u32,
    pub scartati: u32,
}

fn registrato(b: &[u8]) -> Option<Registrato> {
    let n = |i: usize| le32(&b[4 * i..]);
    let s = Statistiche {
        rapporti: n(4),
        intervalli: n(5),
        media_us: n(6),
        cv_x1000: n(7),
        min_us: n(8),
        tratti: n(9),
        lineari: n(10),
        acc_costante: n(11),
        scatti: n(12),
        inversioni: n(13),
        uguali: n(14),
        movimenti: n(15),
    };
    let coerente = s.intervalli.max(s.movimenti) <= s.rapporti
        && s.tratti <= s.movimenti
        && s.lineari.max(s.acc_costante) <= s.tratti
        && s.rapporti <= RAPPORTI_MAX
        && (1..=2).contains(&n(3));
    coerente.then_some(Registrato { vid: n(0).try_into().ok()?, pid: n(1).try_into().ok()?, id: n(2), gamepad: n(3) == 2, s })
}

/// `None` se la forma non è giusta: misura, magia, conteggi nei tetti e coerenti, voci non usate a zero.
pub fn risultato(b: &[u8]) -> Option<Risultato<'_>> {
    let n = |i: usize| le32(&b[4 * i..]);
    if b.len() != RISULTATO_BYTE
        || n(0) != MAGIA
        || n(1) as usize != b.len()
        || n(2) > DURATA_MAX_MS
        || n(3) as usize > DISPOSITIVI_MAX
    {
        return None;
    }
    let (usati, vuoti) = b[20..].split_at(64 * n(3) as usize);
    (usati.chunks_exact(64).all(|d| registrato(d).is_some()) && vuoti.iter().all(|&b| b == 0)).then_some(Risultato {
        b: usati,
        durata_ms: n(2),
        scartati: n(4),
    })
}

impl Risultato<'_> {
    pub fn dispositivi(&self) -> impl Iterator<Item = Registrato> {
        self.b.chunks_exact(64).filter_map(registrato)
    }
}

/// Segnali del movimento: deboli, il server non li conta mai da soli.
pub const M_LINEARE: u32 = 0x01;
pub const M_ACC_COSTANTE: u32 = 0x02;
pub const M_IMPOSSIBILE: u32 = 0x04;
pub const M_UGUALI: u32 = 0x08;
pub const M_OLTRE_ENDPOINT: u32 = 0x10;
pub const M_TEMPI_FISSI: u32 = 0x20;

pub const NOMI: [(u32, &str); 6] = [
    (M_LINEARE, "input_movimento_troppo_lineare"),
    (M_ACC_COSTANTE, "input_accelerazione_costante"),
    (M_IMPOSSIBILE, "input_correzioni_impossibili"),
    (M_UGUALI, "input_rapporti_identici_di_fila"),
    (M_OLTRE_ENDPOINT, "input_frequenza_oltre_endpoint"),
    (M_TEMPI_FISSI, "input_tempi_fissi"),
];

// Soglie PROVVISORIE, da fissare con prove su mouse veri e su KMBox e Arduino in laboratorio.
const MIN_TRATTI: u32 = 30;
const LINEARI_PCT: u64 = 40;
const ACC_PCT: u64 = 30;
const IMPOSSIBILI_MIN: u32 = 5;
const UGUALI_SOGLIA: u32 = 5;
const INTERVALLI_MIN: u32 = 500;
const FISSI_MIN: u32 = 2000;
/// Sotto l'1% è più regolare dell'orologio di Windows.
const FISSI_CV: u32 = 10;

impl Statistiche {
    /// `periodo_us`: periodo minimo dell'endpoint del dispositivo USB corrispondente (0 se non trovato).
    pub fn segnali(&self, periodo_us: u32) -> u32 {
        let se = |vero: bool, bit: u32| if vero { bit } else { 0 };
        let quota = |n: u32, pct: u64| self.tratti >= MIN_TRATTI && u64::from(n) * 100 >= u64::from(self.tratti) * pct;
        // La media include le raffiche, ma su tanti intervalli non può scendere sotto il periodo dell'endpoint.
        let oltre = periodo_us != 0
            && self.intervalli >= INTERVALLI_MIN
            && self.media_us != 0
            && u64::from(self.media_us) * 10 < u64::from(periodo_us) * 8;
        se(quota(self.lineari, LINEARI_PCT), M_LINEARE)
            | se(quota(self.acc_costante, ACC_PCT), M_ACC_COSTANTE)
            | se(self.scatti.saturating_add(self.inversioni) >= IMPOSSIBILI_MIN, M_IMPOSSIBILE)
            | se(self.uguali >= UGUALI_SOGLIA, M_UGUALI)
            | se(oltre, M_OLTRE_ENDPOINT)
            | se(self.intervalli >= FISSI_MIN && self.cv_x1000 <= FISSI_CV, M_TEMPI_FISSI)
    }
}
