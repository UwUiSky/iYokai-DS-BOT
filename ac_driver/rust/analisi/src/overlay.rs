//! ac_driver/rust/analisi/src/overlay.rs
//! =====================================
//! Overlay: file dei programmi noti, nomi con jolly, giudizio sulle finestre sopra il gioco, impostazioni di Discord e forma del
//! risultato che arriva dalla sessione dell'utente. Fa il lavoro di `servizio/overlay_analisi.c`.
//! Funzioni coperte: SPEC D.18, D188, D237

use crate::testi::{Testo, contiene, le32};

pub const PROGRAMMI_MAX: usize = 16;
pub const EXE_MAX: usize = 8;
pub const CARTELLE_MAX: usize = 4;
pub const OGGETTI_MAX: usize = 64;
const RIGA_MAX: usize = 255;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Tipo {
    Sezione = 1,
    Evento,
    Mutex,
    Pipe,
}

/// Un elenco a misura fissa.
#[derive(Clone, Copy)]
pub struct Elenco<T, const N: usize> {
    v: [Option<T>; N],
    n: usize,
}
impl<T: Copy, const N: usize> Elenco<T, N> {
    pub const VUOTO: Self = Self { v: [None; N], n: 0 };
    /// `false` se è pieno.
    fn metti(&mut self, x: T) -> bool {
        self.v.get_mut(self.n).is_some_and(|posto| {
            *posto = Some(x);
            self.n += 1;
            true
        })
    }
    fn pieno(&self) -> bool {
        self.n == N
    }
    pub fn len(&self) -> usize {
        self.n
    }
    pub fn is_empty(&self) -> bool {
        self.n == 0
    }
    pub fn iter(&self) -> impl Iterator<Item = &T> {
        self.v.iter().flatten()
    }
}

#[derive(Clone, Copy)]
pub struct Programma {
    pub nome: Testo<64>,
    pub exe: Elenco<Testo<64>, EXE_MAX>,
    /// Cartelle di AppData\Roaming con settings.json (riga «impostazioni»).
    pub cartelle: Elenco<Testo<64>, CARTELLE_MAX>,
}

#[derive(Clone, Copy)]
pub struct Oggetto {
    /// Overlay a cui appartiene.
    pub nome: Testo<64>,
    pub tipo: Tipo,
    pub modello: Testo<64>,
}

pub struct Dati {
    pub programmi: Elenco<Programma, PROGRAMMI_MAX>,
    pub oggetti: Elenco<Oggetto, OGGETTI_MAX>,
    pub righe_scartate: u32,
}

impl Dati {
    pub const VUOTI: Self = Self { programmi: Elenco::VUOTO, oggetti: Elenco::VUOTO, righe_scartate: 0 };

    /// Legge il testo del file. Ciò che non vale o supera i tetti si scarta e si conta.
    pub fn carica(&mut self, testo: &[u8]) {
        *self = Self::VUOTI;
        for riga in testo.split(|&c| c == b'\n') {
            let mut riga = &riga[..riga.len().min(RIGA_MAX)];
            while let [prima @ .., b'\r' | b' '] = riga {
                riga = prima
            }
            if !riga.is_empty() && riga[0] != b'#' {
                self.righe_scartate += self.riga(riga.split(|&c| c == 0).next().unwrap_or_default())
            }
        }
    }

    /// Restituisce quante voci ha scartato.
    fn riga(&mut self, riga: &[u8]) -> u32 {
        let mut campi = [&[][..]; 4];
        let n = campi.iter_mut().zip(riga.split(|&c| c == b'|')).map(|(c, v)| *c = v).count();
        match (campi[0], n) {
            (b"programma", 3) if !self.programmi.pieno() => self.programma(campi[1], campi[2]),
            (b"oggetto", 4) if !self.oggetti.pieno() => self.oggetto(campi[1], campi[2], campi[3]).is_none().into(),
            (b"impostazioni", 3) => self.impostazioni(campi[1], campi[2]),
            _ => 1,
        }
    }

    fn programma(&mut self, nome: &[u8], elenco: &[u8]) -> u32 {
        let Some(nome) = Testo::intero(nome) else { return 1 };
        let mut p = Programma { nome, exe: Elenco::VUOTO, cartelle: Elenco::VUOTO };
        for exe in elenco.split(|&c| c == b',').take(EXE_MAX).filter_map(Testo::intero) {
            p.exe.metti(exe);
        }
        if p.exe.is_empty() {
            return 1;
        }
        self.programmi.metti(p);
        (elenco.split(|&c| c == b',').count() > EXE_MAX).into()
    }

    fn oggetto(&mut self, nome: &[u8], tipo: &[u8], modello: &[u8]) -> Option<()> {
        let tipo = match tipo {
            b"sezione" => Tipo::Sezione,
            b"evento" => Tipo::Evento,
            b"mutex" => Tipo::Mutex,
            b"pipe" => Tipo::Pipe,
            _ => return None,
        };
        self.oggetti.metti(Oggetto { nome: Testo::intero(nome)?, tipo, modello: Testo::intero(modello)? }).then_some(())
    }

    fn impostazioni(&mut self, nome: &[u8], elenco: &[u8]) -> u32 {
        let Some(p) = self.programmi.v.iter_mut().flatten().find(|p| p.nome.s() == nome) else { return 1 };
        let mut scartate = 0;
        for cartella in elenco.split(|&c| c == b',') {
            if p.cartelle.pieno() {
                break;
            }
            // Solo un nome di cartella semplice: niente separatori, niente «..».
            let semplice = !cartella.iter().any(|c| b"\\/:".contains(c)) && !contiene(cartella, b"..");
            match Testo::intero(cartella).filter(|_| semplice) {
                Some(c) => _ = p.cartelle.metti(c),
                None => scartate += 1,
            }
        }
        scartate
    }

    /// Posizione del programma che ha quel file eseguibile.
    pub fn programma_noto(&self, exe: &[u8]) -> Option<usize> {
        self.programmi.iter().position(|p| p.exe.iter().any(|m| corrisponde(m.s(), exe)))
    }
}

/// Confronto di un nome con un modello (`*` e `?`), senza badare alle maiuscole.
pub fn corrisponde(modello: &[u8], nome: &[u8]) -> bool {
    let (mut m, mut n, mut stella) = (0, 0, None);
    while n < nome.len() {
        match (modello.get(m), stella) {
            (Some(b'*'), _) => {
                stella = Some((m, n));
                m += 1
            }
            (Some(&c), _) if c == b'?' || c.eq_ignore_ascii_case(&nome[n]) => (m, n) = (m + 1, n + 1),
            (_, Some((s, ripresa))) => {
                stella = Some((s, ripresa + 1));
                (m, n) = (s + 1, ripresa + 1)
            }
            _ => return false,
        }
    }
    modello[m..].iter().all(|&c| c == b'*')
}

pub const F_ESCLUSA_CATTURA: u32 = 0x01;
/// Copre almeno metà dell'area del gioco.
pub const F_COPRE_GIOCO: u32 = 0x02;
/// A strati e non prende il clic.
pub const F_TRASPARENTE: u32 = 0x04;
pub const F_IN_PRIMO_PIANO: u32 = 0x08;
pub const F_PROGRAMMA_NOTO: u32 = 0x10;
const F_VALIDI: u32 = 0x1F;

/// Segnale forte.
pub const S_ESCLUSA_SUL_GIOCO: u32 = 0x01;
pub const S_ESCLUSA: u32 = 0x02;
/// Trasparente e sul gioco, di un programma che non è un overlay noto.
pub const S_SOPRA_NON_NOTA: u32 = 0x04;

pub const NOMI: [(u32, &str); 3] = [
    (S_ESCLUSA_SUL_GIOCO, "finestra_esclusa_dalla_cattura_sul_gioco"),
    (S_ESCLUSA, "finestra_esclusa_dalla_cattura"),
    (S_SOPRA_NON_NOTA, "finestra_trasparente_sul_gioco_non_nota"),
];

pub fn giudica_finestra(f: u32) -> u32 {
    let esclusa = match (f & F_ESCLUSA_CATTURA != 0, f & F_COPRE_GIOCO != 0) {
        (true, true) => S_ESCLUSA_SUL_GIOCO,
        (true, false) => S_ESCLUSA,
        _ => 0,
    };
    let sopra = F_TRASPARENTE | F_COPRE_GIOCO | F_IN_PRIMO_PIANO;
    esclusa | if f & (sopra | F_PROGRAMMA_NOTO) == sopra { S_SOPRA_NON_NOTA } else { 0 }
}

/// Quanta parte dell'area `sotto` è coperta da `sopra` (0-100). Rettangoli come sinistra, alto, destra, basso.
pub fn copertura(sopra: [i32; 4], sotto: [i32; 4]) -> u32 {
    let (a, b) = (sopra.map(f64::from), sotto.map(f64::from));
    let (largo, alto) = (a[2].min(b[2]) - a[0].max(b[0]), a[3].min(b[3]) - a[1].max(b[1]));
    if largo <= 0.0 || alto <= 0.0 {
        return 0;
    }
    (largo * alto * 100.0 / ((b[2] - b[0]) * (b[3] - b[1]))) as u32
}

/// Le impostazioni locali di Discord: le voci la cui chiave contiene «overlay».
pub const VOCI_MAX: usize = 8;
const FILE_MAX: usize = 256 * 1024;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Valore {
    Altro = 0,
    Booleano,
    Numero,
    Testo,
}

#[derive(Clone, Copy)]
pub struct Voce {
    pub chiave: Testo<48>,
    /// true, false, un numero o un testo breve e semplice; altro è «?».
    pub valore: Testo<48>,
    pub tipo: Valore,
}

#[derive(Clone, Copy)]
pub struct Impostazioni {
    pub voci: Elenco<Voce, VOCI_MAX>,
    pub scartate: u32,
}

/// Una stringa JSON da `*p` (che è `"`), con le sequenze «\» saltate. Il secondo valore dice se è pulita e intera.
fn stringa(t: &[u8], p: &mut usize) -> Option<(Testo<48>, bool)> {
    let (mut s, mut pulita) = (Testo::VUOTO, true);
    *p += 1;
    loop {
        match *t.get(*p)? {
            b'"' => break,
            b'\\' => {
                pulita = false;
                *p += 2;
                continue;
            }
            c => {
                pulita &= (0x20..0x7F).contains(&c) && s.n < 47;
                if s.n < 47 {
                    s.metti(c)
                }
            }
        }
        *p += 1;
    }
    *p += 1;
    Some((s, pulita))
}

fn salta_spazi(t: &[u8], p: usize) -> usize {
    p + t[p..].iter().take_while(|c| b" \t\r\n".contains(c)).count()
}

fn valore(t: &[u8], p: usize) -> (Testo<48>, Valore) {
    let resto = &t[p..];
    let numerico = |c: &u8| c.is_ascii_digit() || *c == b'-';
    if resto.starts_with(b"true") {
        return (Testo::tagliato(b"true"), Valore::Booleano);
    }
    if resto.starts_with(b"false") {
        return (Testo::tagliato(b"false"), Valore::Booleano);
    }
    if resto.first() == Some(&b'"')
        && let Some((s, true)) = stringa(t, &mut { p })
    {
        return (s, Valore::Testo);
    }
    if resto.first().is_some_and(numerico) {
        let n = resto.iter().take_while(|c| numerico(c) || **c == b'.').count();
        return (Testo::tagliato(&resto[..n]), Valore::Numero);
    }
    (Testo::tagliato(b"?"), Valore::Altro)
}

pub fn impostazioni(testo: &[u8]) -> Impostazioni {
    let (t, mut p) = (&testo[..testo.len().min(FILE_MAX)], 0);
    let mut r = Impostazioni { voci: Elenco::VUOTO, scartate: 0 };
    while let Some(n) = t.get(p..).and_then(|r| r.iter().position(|&c| c == b'"')) {
        p += n;
        let Some((chiave, _)) = stringa(t, &mut p) else { break };
        let q = salta_spazi(t, p);
        if t.get(q) != Some(&b':') {
            continue; // era un valore, non una chiave
        }
        p = salta_spazi(t, q + 1);
        if contiene(chiave.s(), b"overlay") {
            let (valore, tipo) = valore(t, p);
            r.scartate += u32::from(!r.voci.metti(Voce { chiave, valore, tipo }));
        }
    }
    r
}

impl Impostazioni {
    /// `Some(true)`: tutte le voci booleane dicono false. `None`: non ce ne sono, quindi non si sa.
    pub fn overlay_spento(&self) -> Option<bool> {
        let mut booleane = self.voci.iter().filter(|v| v.tipo == Valore::Booleano).peekable();
        booleane.peek()?;
        Some(booleane.all(|v| v.valore.s() != b"true"))
    }
}

/// Il risultato del Desktop, che gira come l'utente attivo: il servizio non se ne fida e ne controlla la forma. Mai immagini.
pub const AIUTANTE_BYTE: usize = 840 + 160 * FINESTRE_MAX;
pub const FINESTRE_MAX: usize = 64;
const AIUTANTE_MAGIA: u32 = 0x3155_4941; // "AIU1"

/// Esito di una cattura di prova di una finestra esclusa.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Cattura {
    NonProvata = -1,
    Fallita = 0,
    Contenuto = 1,
    Nera = 2,
}

/// `campioni` pixel guardati, `non_neri` quelli con colore: meno di 1 su 1000 vuol dire nera.
pub fn cattura_esito(riuscita: bool, campioni: u32, non_neri: u32) -> Cattura {
    match u64::from(non_neri) * 1000 {
        _ if !riuscita || campioni == 0 => Cattura::Fallita,
        n if n < campioni.into() => Cattura::Nera,
        _ => Cattura::Contenuto,
    }
}

#[derive(Clone, Copy)]
pub struct Finestra<'a> {
    pub hwnd: u64,
    pub pid: u32,
    pub flags: u32,
    pub affinita: u32,
    pub copre: u32,
    pub cattura: Cattura,
    pub exe: &'a [u8],
    pub classe: &'a [u8],
}

pub struct Aiutante<'a> {
    b: &'a [u8],
    pub gioco_visto: bool,
    pub finestre_scartate: u32,
    /// Il file delle impostazioni dell'utente c'era.
    pub impostazioni_lette: bool,
    /// Posizione nel file dei dati.
    pub programma: Option<usize>,
    pub impostazioni: Impostazioni,
}

/// Il testo fino allo zero; `None` se manca lo zero o c'è un carattere non stampabile.
fn testo_chiuso(b: &[u8]) -> Option<&[u8]> {
    let t = &b[..b.iter().position(|&c| c == 0)?];
    t.iter().all(|c| (0x20..0x7F).contains(c)).then_some(t)
}

fn finestra(b: &[u8]) -> Option<Finestra<'_>> {
    let n = |i: usize| le32(&b[i..]);
    let cattura = match n(24) as i32 {
        -1 => Cattura::NonProvata,
        0 => Cattura::Fallita,
        1 => Cattura::Contenuto,
        2 => Cattura::Nera,
        _ => return None,
    };
    let (exe, classe) = (testo_chiuso(&b[28..92])?, testo_chiuso(&b[92..156])?);
    let f = Finestra {
        hwnd: u64::from(n(4)) << 32 | u64::from(n(0)),
        pid: n(8),
        flags: n(12),
        affinita: n(16),
        copre: n(20),
        cattura,
        exe,
        classe,
    };
    (f.copre <= 100 && f.flags & !F_VALIDI == 0).then_some(f)
}

fn voce(b: &[u8]) -> Option<Voce> {
    let tipo =
        [Valore::Altro, Valore::Booleano, Valore::Numero, Valore::Testo].into_iter().find(|t| *t as u32 == le32(&b[96..]))?;
    Some(Voce { chiave: Testo::tagliato(testo_chiuso(&b[..48])?), valore: Testo::tagliato(testo_chiuso(&b[48..96])?), tipo })
}

/// `None` se la forma non è giusta: misura, magia, conteggi, testi, percentuali, esiti e indice del programma.
pub fn aiutante(b: &[u8], n_programmi: usize) -> Option<Aiutante<'_>> {
    if b.len() != AIUTANTE_BYTE {
        return None;
    }
    let n = |i: usize| le32(&b[4 * i..]);
    let si_no = |v: u32| (v <= 1).then_some(v == 1);
    if n(0) != AIUTANTE_MAGIA || n(1) as usize != AIUTANTE_BYTE || n(3) as usize > FINESTRE_MAX || n(7) as usize > VOCI_MAX {
        return None;
    }
    let programma = match n(6) {
        u32::MAX => None,
        i => Some(i as usize).filter(|&i| i < n_programmi).map(Some)?,
    };
    let mut voci = Elenco::VUOTO;
    for v in b[36..836].chunks_exact(100).take(n(7) as usize) {
        voci.metti(voce(v)?);
    }
    let r = Aiutante {
        b: &b[840..840 + 160 * n(3) as usize],
        gioco_visto: si_no(n(2))?,
        finestre_scartate: n(4),
        impostazioni_lette: si_no(n(5))?,
        programma,
        impostazioni: Impostazioni { voci, scartate: n(8) },
    };
    r.b.chunks_exact(160).all(|f| finestra(f).is_some()).then_some(r)
}

impl Aiutante<'_> {
    pub fn finestre(&self) -> impl Iterator<Item = Finestra<'_>> {
        self.b.chunks_exact(160).filter_map(finestra)
    }
}
