//! ac_driver/rust/analisi/src/torneo.rs
//! ====================================
//! Messaggio del torneo firmato dal server: formato stretto e controlli dopo la firma (come `servizio/torneo_analisi.c`).
//! Funzioni coperte: SPEC D.18, D210, D237

pub const AZIONI: [&[u8]; 7] = [b"apri", b"chiudi", b"riavvio", b"sonde_spegni", b"pulizia", b"fine", b"gioco_0"];
pub const APRI: i32 = 1;
pub const CHIUDI: i32 = 2;
pub const RIAVVIO: i32 = 3;
pub const SONDE_SPEGNI: i32 = 4;
pub const PULIZIA: i32 = 5;
pub const FINE: i32 = 6;
pub const GIOCO_0: i32 = 7;
pub const TESTO_MAX: usize = 420;
pub const INTESTAZIONE: &[u8] = b"IYAC-TORNEO 1";
const APRI_MAX_S: u64 = 72 * 3600;
const AUTORIZZAZIONE_MAX_S: u64 = 600;
pub const ANTICIPO_S: u64 = 300;

pub struct Messaggio {
    pub azione: i32,
    pub torneo: u64,
    pub build: [u8; 32],
    pub sessione: [u8; 32],
    pub scadenza: u64,
    pub nonce: [u8; 32],
    pub firma: [u8; 64],
    pub firmata: usize,
}

fn esa<const N: usize>(s: &[u8]) -> Option<[u8; N]> {
    if s.len() != 2 * N {
        return None;
    }
    let c = |b: u8| match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        _ => None,
    };
    let mut o = [0; N];
    for (o, p) in o.iter_mut().zip(s.chunks_exact(2)) {
        *o = c(p[0])? << 4 | c(p[1])?
    }
    Some(o)
}
fn decimale(s: &[u8]) -> Option<u64> {
    if s.is_empty() || s.len() > 19 || s[0] == b'0' {
        return None;
    }
    s.iter().try_fold(0u64, |v, &c| c.is_ascii_digit().then(|| v * 10 + u64::from(c - b'0')))
}
pub fn leggi(t: &[u8]) -> Option<Messaggio> {
    if t.is_empty() || t.len() > TESTO_MAX {
        return None;
    }
    let mut r = t.split(|&c| c == b'\n');
    if r.next()? != INTESTAZIONE {
        return None;
    }
    let a = r.next()?;
    let azione = AZIONI.iter().position(|x| *x == a)? as i32 + 1;
    let (torneo, build, sessione, scadenza, nonce) =
        (decimale(r.next()?)?, esa(r.next()?)?, esa(r.next()?)?, decimale(r.next()?)?, esa(r.next()?)?);
    let firma = r.next()?;
    let m = Messaggio {
        azione,
        torneo,
        build,
        sessione,
        scadenza,
        nonce,
        firma: esa(firma.strip_prefix(b"FIRMA ")?)?,
        firmata: t.len() - firma.len() - 1,
    };
    r.next().is_none().then_some(m)
}

/// Perché un messaggio con la firma giusta non vale adesso. I numeri sono gli `IYAC_TORNEO_*` del C.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
#[repr(i32)]
pub enum Rifiuto {
    Azione = 2,
    AltroTorneo = 3,
    AltraBuild = 4,
    AltraSessione = 5,
    Nonce = 6,
    Scaduto = 7,
    TroppoLungo = 8,
}

/// Confronto a tempo costante.
fn uguali(a: &[u8; 32], b: &[u8; 32]) -> bool {
    a.iter().zip(b).fold(0, |d, (x, y)| d | (x ^ y)) == 0
}

pub struct Atteso<'a> {
    pub azione: i32,
    pub torneo: u64,
    pub build: &'a [u8; 32],
    pub sessione: &'a [u8; 32],
    pub nonce: Option<&'a [u8; 32]>,
    pub ora: u64,
}

pub fn controlla(m: &Messaggio, a: &Atteso) -> Result<(), Rifiuto> {
    if m.azione != a.azione {
        return Err(Rifiuto::Azione);
    }
    if a.torneo == 0 || m.torneo != a.torneo {
        return Err(Rifiuto::AltroTorneo);
    }
    if !uguali(&m.build, a.build) {
        return Err(Rifiuto::AltraBuild);
    }
    if !uguali(&m.sessione, a.sessione) {
        return Err(Rifiuto::AltraSessione);
    }
    if a.nonce.is_some_and(|n| !uguali(&m.nonce, n)) {
        return Err(Rifiuto::Nonce);
    }
    let massimo = if m.azione == APRI { APRI_MAX_S } else { AUTORIZZAZIONE_MAX_S } + ANTICIPO_S;
    match m.scadenza.checked_sub(a.ora) {
        None | Some(0) => Err(Rifiuto::Scaduto),
        Some(resto) if resto > massimo => Err(Rifiuto::TroppoLungo),
        Some(_) => Ok(()),
    }
}
