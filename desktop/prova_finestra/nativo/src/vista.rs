//! desktop/prova_finestra/nativo/src/vista.rs
//! ==========================================
//! Lo stato della finestra, dove sta ogni pezzo e come si disegna, con Direct2D e DirectWrite.
//! Funzioni coperte: D237 (#189)

use windows::{
    Win32::{
        Foundation::{D2DERR_RECREATE_TARGET, HWND, RECT},
        Graphics::{Direct2D::{Common::*, *}, DirectWrite::*, Gdi::InvalidateRect},
        UI::{HiDpi::GetDpiForWindow, WindowsAndMessaging::GetClientRect},
    },
    core::{Result, w},
};

use crate::dati::{self, Avviso, LINGUE, PAGINE, TIPI, Testi};

pub const NAV: f32 = 190.0;
pub const ALTA_VOCE: f32 = 38.0;
pub const ALTA_RIGA: f32 = 46.0;
const BORDO: f32 = 30.0;

/// Ogni pezzo della finestra: lo stesso nome serve al mouse, alla tastiera e ai lettori di schermo.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Pezzo {
    Nav,
    Voce(usize),
    Titolo,
    Bottone(usize),
    Elenco,
    Riga(usize),
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Azione {
    Aggiorna,
    Apri,
    Letto,
    Tutti,
    Lingua,
    Tema,
    Lettore,
}

#[derive(Clone, Copy, Default, PartialEq)]
pub struct Area {
    pub x: f32,
    pub y: f32,
    pub l: f32,
    pub a: f32,
}

impl Area {
    pub fn dentro(&self, x: f32, y: f32) -> bool {
        x >= self.x && y >= self.y && x < self.x + self.l && y < self.y + self.a
    }
    fn d2d(&self) -> D2D_RECT_F {
        D2D_RECT_F { left: self.x, top: self.y, right: self.x + self.l, bottom: self.y + self.a }
    }
    fn stretta(&self, s: f32) -> Self {
        Self { x: self.x + s, y: self.y + s, l: self.l - 2.0 * s, a: self.a - 2.0 * s }
    }
}

pub struct Tema {
    pub fondo: u32,
    pub superficie: u32,
    pub testo: u32,
    pub secondario: u32,
    pub accento: u32,
    pub bordo: u32,
}
const SCURO: Tema = Tema { fondo: 0x07070b, superficie: 0x2A2928, testo: 0xC8C4BC, secondario: 0x8A8680, accento: 0xC24A3A, bordo: 0x3a3837 };
const CHIARO: Tema = Tema { fondo: 0xECE8E1, superficie: 0xDDD8CF, testo: 0x1d1c1a, secondario: 0x5d5a55, accento: 0xB03F30, bordo: 0xbdb7ab };
const SULL_ACCENTO: u32 = 0xECE8E1;

fn colore(c: u32) -> D2D1_COLOR_F {
    let v = |s: u32| ((c >> s) & 255) as f32 / 255.0;
    D2D1_COLOR_F { r: v(16), g: v(8), b: v(0), a: 1.0 }
}

struct Caratteri {
    normale: IDWriteTextFormat,
    grassetto: IDWriteTextFormat,
    voce: IDWriteTextFormat,
    titolo: IDWriteTextFormat,
}

pub struct Vista {
    pub finestra: HWND,
    pub combo: HWND,
    fabbrica: ID2D1Factory,
    scrittura: IDWriteFactory,
    caratteri: Caratteri,
    tela: Option<(ID2D1HwndRenderTarget, ID2D1SolidColorBrush)>,
    software: bool,
    pub avvisi: Vec<Avviso>,
    pub visibili: Vec<usize>,
    pub testi: Testi,
    pub lingua: usize,
    pub tipo: usize,
    pub chiaro: bool,
    pub pagina: usize,
    pub scelto: Option<usize>,
    pub scorri: f32,
    pub fuoco: Option<Pezzo>,
    pub fuoco_visibile: bool,
    pub sopra: Option<Pezzo>,
    pub trascina: Option<f32>,
    pub scala: f32,
    larga: f32,
    alta: f32,
    pub bottoni: Vec<(Azione, String, Area)>,
}

impl Vista {
    pub fn nuova() -> Result<Self> {
        let (fabbrica, scrittura): (ID2D1Factory, IDWriteFactory) =
            unsafe { (D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, None)?, DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED)?) };
        let c = |misura, peso| -> Result<IDWriteTextFormat> {
            unsafe {
                let f = scrittura.CreateTextFormat(w!("Segoe UI"), None, peso, DWRITE_FONT_STYLE_NORMAL, DWRITE_FONT_STRETCH_NORMAL, misura, w!("it"))?;
                f.SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP)?;
                f.SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER)?;
                let puntini = scrittura.CreateEllipsisTrimmingSign(&f)?;
                f.SetTrimming(&DWRITE_TRIMMING { granularity: DWRITE_TRIMMING_GRANULARITY_CHARACTER, ..Default::default() }, &puntini)?;
                Ok(f)
            }
        };
        let caratteri = Caratteri {
            normale: c(13.0, DWRITE_FONT_WEIGHT_NORMAL)?,
            grassetto: c(13.0, DWRITE_FONT_WEIGHT_BOLD)?,
            voce: c(14.0, DWRITE_FONT_WEIGHT_NORMAL)?,
            titolo: c(22.0, DWRITE_FONT_WEIGHT_NORMAL)?,
        };
        let mut v = Self {
            finestra: HWND::default(),
            combo: HWND::default(),
            fabbrica,
            scrittura,
            caratteri,
            tela: None,
            software: std::env::args().any(|a| a == "--software"),
            avvisi: dati::avvisi(),
            visibili: vec![],
            testi: Testi::nuovi("it"),
            lingua: 0,
            tipo: 0,
            chiaro: false,
            pagina: 1,
            scelto: None,
            scorri: 0.0,
            fuoco: None,
            fuoco_visibile: false,
            sopra: None,
            trascina: None,
            scala: 1.0,
            larga: 0.0,
            alta: 0.0,
            bottoni: vec![],
        };
        v.filtra();
        Ok(v)
    }

    pub fn tema(&self) -> &'static Tema {
        if self.chiaro { &CHIARO } else { &SCURO }
    }

    // ------------------------------------------------ dati
    pub fn filtra(&mut self) {
        self.visibili = (0..self.avvisi.len()).filter(|&i| self.tipo == 0 || self.avvisi[i].tipo == TIPI[self.tipo - 1]).collect();
        self.scelto = None;
        self.scorri = 0.0;
    }

    pub fn non_letti(&self) -> usize {
        self.avvisi.iter().filter(|a| !a.letto).count()
    }

    pub fn tipi(&self) -> Vec<String> {
        std::iter::once(self.testi.t("avvisi_tutti")).chain(TIPI.iter().map(|t| self.testi.t(&format!("tipo_{t}")))).collect()
    }

    pub fn cambia_lingua(&mut self) {
        self.lingua = (self.lingua + 1) % LINGUE.len();
        self.testi = Testi::nuovi(LINGUE[self.lingua].0);
    }

    pub fn attivo(&self, a: Azione) -> bool {
        !matches!(a, Azione::Apri | Azione::Letto) || self.scelto.is_some()
    }

    /// Ciò che si legge su un pezzo, e che il lettore di schermo dice.
    pub fn nome(&self, p: Pezzo) -> String {
        match p {
            Pezzo::Nav => "iYokai".into(),
            Pezzo::Voce(i) => self.testi.t(&format!("nav_{}", PAGINE[i])),
            Pezzo::Titolo | Pezzo::Elenco if self.pagina == 1 => self.testi.t("avvisi_titolo"),
            Pezzo::Titolo | Pezzo::Elenco => self.nome(Pezzo::Voce(self.pagina)),
            Pezzo::Bottone(i) => self.bottoni.get(i).map(|b| b.1.clone()).unwrap_or_default(),
            Pezzo::Riga(i) => self.riga(i).map(|a| format!("{} {}. {}", a.quando, self.testi.titolo(a), a.testo)).unwrap_or_default(),
        }
    }

    pub fn riga(&self, i: usize) -> Option<&Avviso> {
        self.visibili.get(i).map(|&n| &self.avvisi[n])
    }

    // ------------------------------------------------ dove sta ogni pezzo (misure a 96 punti per pollice)
    pub fn misura(&mut self) {
        let mut r = RECT::default();
        unsafe {
            let _ = GetClientRect(self.finestra, &mut r);
            self.scala = GetDpiForWindow(self.finestra).max(96) as f32 / 96.0;
        }
        self.larga = r.right as f32 / self.scala;
        self.alta = r.bottom as f32 / self.scala;
        if let Some((t, _)) = &self.tela {
            unsafe {
                t.SetDpi(96.0 * self.scala, 96.0 * self.scala);
                let _ = t.Resize(&D2D_SIZE_U { width: r.right.max(1) as u32, height: r.bottom.max(1) as u32 });
            }
        }
        self.disponi();
    }

    pub fn disponi(&mut self) {
        let voci: &[(Azione, &str)] = match self.pagina {
            1 => &[(Azione::Aggiorna, "avvisi_aggiorna"), (Azione::Apri, "avvisi_apri"), (Azione::Letto, "avvisi_letto"), (Azione::Tutti, "avvisi_tutti_letti")],
            _ => &[(Azione::Lingua, "Lingua"), (Azione::Tema, "Tema"), (Azione::Lettore, "Lettore")],
        };
        let mut b: Vec<_> = voci.iter().map(|&(a, k)| { let t = self.testi.t(k); let l = self.larghezza(&t) + 28.0; (a, t, l) }).collect();
        let totale: f32 = b.iter().map(|x| x.2 + 6.0).sum::<f32>() - 6.0;
        let mut x = if self.pagina == 1 { self.larga - BORDO - totale } else { NAV + BORDO };
        self.bottoni = b.drain(..).map(|(a, t, l)| { let q = Area { x, y: 70.0, l, a: 32.0 }; x += l + 6.0; (a, t, q) }).collect();
        self.scorri = self.scorri.clamp(0.0, self.massimo());
    }

    fn larghezza(&self, t: &str) -> f32 {
        let u: Vec<u16> = t.encode_utf16().collect();
        let mut m = DWRITE_TEXT_METRICS::default();
        unsafe {
            if let Ok(l) = self.scrittura.CreateTextLayout(&u, &self.caratteri.normale, 1000.0, 32.0) {
                let _ = l.GetMetrics(&mut m);
            }
        }
        m.width.ceil()
    }

    pub fn massimo(&self) -> f32 {
        (self.visibili.len() as f32 * ALTA_RIGA + 2.0 - self.area(Pezzo::Elenco).a).max(0.0)
    }

    pub fn area(&self, p: Pezzo) -> Area {
        let elenco = Area { x: NAV + BORDO, y: 112.0, l: (self.larga - NAV - 2.0 * BORDO).max(0.0), a: (self.alta - 112.0 - BORDO).max(0.0) };
        match p {
            Pezzo::Nav => Area { x: 0.0, y: 0.0, l: NAV, a: self.alta },
            Pezzo::Voce(i) => Area { x: 0.0, y: i as f32 * ALTA_VOCE, l: NAV - 1.0, a: ALTA_VOCE },
            Pezzo::Titolo => Area { x: NAV + BORDO, y: BORDO, l: elenco.l, a: 32.0 },
            Pezzo::Bottone(i) => self.bottoni.get(i).map(|b| b.2).unwrap_or_default(),
            Pezzo::Elenco => elenco,
            Pezzo::Riga(i) => Area { x: elenco.x + 1.0, y: elenco.y + 1.0 + i as f32 * ALTA_RIGA - self.scorri, l: elenco.l - 2.0, a: ALTA_RIGA },
        }
    }

    /// La barra di scorrimento: la guida e il cursore. Niente se tutto è già a vista.
    pub fn cursore(&self) -> Option<(Area, Area)> {
        let (e, m) = (self.area(Pezzo::Elenco), self.massimo());
        if self.pagina != 1 || m <= 0.0 {
            return None;
        }
        let guida = Area { x: e.x + e.l - 12.0, y: e.y + 2.0, l: 10.0, a: e.a - 4.0 };
        let a = (guida.a * e.a / (e.a + m)).max(24.0);
        Some((guida, Area { y: guida.y + (guida.a - a) * self.scorri / m, a, ..guida }))
    }

    pub fn sotto(&self, x: f32, y: f32) -> Option<Pezzo> {
        if x < NAV {
            return (0..PAGINE.len()).map(Pezzo::Voce).find(|&p| self.area(p).dentro(x, y));
        }
        if let Some(p) = (0..self.bottoni.len()).map(Pezzo::Bottone).find(|&p| self.area(p).dentro(x, y)) {
            return Some(p);
        }
        let e = self.area(Pezzo::Elenco);
        if self.pagina == 1 && e.dentro(x, y) {
            let i = ((y - e.y - 1.0 + self.scorri) / ALTA_RIGA) as usize;
            return Some(if i < self.visibili.len() { Pezzo::Riga(i) } else { Pezzo::Elenco });
        }
        None
    }

    pub fn mostra_riga(&mut self, i: usize) {
        let (y, a) = (i as f32 * ALTA_RIGA, self.area(Pezzo::Elenco).a - 2.0);
        self.scorri = self.scorri.min(y).max(y + ALTA_RIGA - a).clamp(0.0, self.massimo());
    }

    pub fn ridisegna(&self) {
        unsafe {
            let _ = InvalidateRect(Some(self.finestra), None, false);
        }
    }

    // ------------------------------------------------ disegno
    /// Nella barra di Windows la finestra non si vede: la tela si butta, e con lei la memoria della scheda grafica.
    pub fn butta_la_tela(&mut self) {
        self.tela = None;
    }

    fn prepara_la_tela(&mut self) -> Result<()> {
        if self.tela.is_none() {
            let dpi = 96.0 * self.scala;
            let misura = D2D_SIZE_U { width: (self.larga * self.scala).round().max(1.0) as u32, height: (self.alta * self.scala).round().max(1.0) as u32 };
            let come = D2D1_RENDER_TARGET_PROPERTIES {
                r#type: if self.software { D2D1_RENDER_TARGET_TYPE_SOFTWARE } else { D2D1_RENDER_TARGET_TYPE_DEFAULT },
                dpiX: dpi,
                dpiY: dpi,
                ..Default::default()
            };
            let dove = D2D1_HWND_RENDER_TARGET_PROPERTIES { hwnd: self.finestra, pixelSize: misura, presentOptions: D2D1_PRESENT_OPTIONS_NONE };
            unsafe {
                let t = self.fabbrica.CreateHwndRenderTarget(&come, &dove)?;
                let p = t.CreateSolidColorBrush(&colore(0), None)?;
                self.tela = Some((t, p));
            }
        }
        Ok(())
    }

    pub fn disegna(&mut self) -> Result<()> {
        self.prepara_la_tela()?;
        let Some((t, p)) = self.tela.clone() else { return Ok(()) };
        let esito = unsafe {
            t.BeginDraw();
            self.dipingi(&Pennello { t: &t, p: &p });
            t.EndDraw(None, None)
        };
        if let Err(e) = &esito
            && e.code() == D2DERR_RECREATE_TARGET
        {
            self.tela = None; // la scheda grafica è ripartita: si rifà la tela al prossimo giro
            self.ridisegna();
            return Ok(());
        }
        esito
    }

    fn dipingi(&self, d: &Pennello) {
        let (t, c) = (self.tema(), &self.caratteri);
        unsafe { d.t.Clear(Some(&colore(t.fondo))) };
        for i in 0..PAGINE.len() {
            let (p, a) = (Pezzo::Voce(i), self.area(Pezzo::Voce(i)));
            let scelta = i == self.pagina;
            if scelta || self.sopra == Some(p) {
                d.pieno(a, if scelta { t.accento } else { t.superficie });
            }
            d.testo(&self.nome(p), &c.voce, Area { x: 14.0, l: a.l - 28.0, ..a }, if scelta { SULL_ACCENTO } else { t.testo });
        }
        d.pieno(Area { x: NAV - 1.0, y: 0.0, l: 1.0, a: self.alta }, t.bordo);
        d.testo(&self.nome(Pezzo::Titolo), &c.titolo, self.area(Pezzo::Titolo), t.testo);
        for (i, (azione, testo, a)) in self.bottoni.iter().enumerate() {
            let attivo = self.attivo(*azione);
            d.scheda(*a, t.superficie, if attivo && self.sopra == Some(Pezzo::Bottone(i)) { t.accento } else { t.bordo });
            d.testo(testo, &c.normale, Area { x: a.x + 14.0, l: a.l - 13.0, ..*a }, if attivo { t.testo } else { t.secondario });
        }
        if self.pagina == 1 {
            self.dipingi_elenco(d);
        }
        if self.fuoco_visibile
            && let Some(p) = self.fuoco
        {
            d.contorno(self.area(p).stretta(1.5), t.testo);
        }
    }

    fn dipingi_elenco(&self, d: &Pennello) {
        let (t, c, e) = (self.tema(), &self.caratteri, self.area(Pezzo::Elenco));
        d.scheda(e, t.superficie, t.bordo);
        if self.visibili.is_empty() {
            d.testo(&self.testi.t("avvisi_vuoto"), &c.normale, Area { x: e.x + 10.0, y: e.y, l: e.l, a: ALTA_RIGA }, t.secondario);
        }
        unsafe { d.t.PushAxisAlignedClip(&e.stretta(1.0).d2d(), D2D1_ANTIALIAS_MODE_ALIASED) };
        let prima = (self.scorri / ALTA_RIGA) as usize;
        for i in prima..self.visibili.len().min(prima + (e.a / ALTA_RIGA) as usize + 2) {
            let (a, Some(v)) = (self.area(Pezzo::Riga(i)), self.riga(i)) else { continue };
            let scelta = self.scelto == Some(i);
            if scelta {
                d.pieno(a, t.accento);
            }
            let colore = if scelta { SULL_ACCENTO } else { t.testo };
            let meta = Area { x: a.x + 9.0, y: a.y + 4.0, l: a.l - 28.0, a: 19.0 };
            d.testo(&format!("{}  {}", v.quando, self.testi.titolo(v)), if v.letto { &c.normale } else { &c.grassetto }, meta, colore);
            d.testo(&v.testo, &c.normale, Area { y: a.y + 23.0, ..meta }, colore);
        }
        unsafe { d.t.PopAxisAlignedClip() };
        if let Some((_, k)) = self.cursore() {
            d.pieno(Area { x: k.x + 3.0, l: 5.0, ..k }, if self.trascina.is_some() { t.testo } else { t.secondario });
        }
    }
}

struct Pennello<'a> {
    t: &'a ID2D1HwndRenderTarget,
    p: &'a ID2D1SolidColorBrush,
}

impl Pennello<'_> {
    fn pieno(&self, a: Area, c: u32) {
        unsafe {
            self.p.SetColor(&colore(c));
            self.t.FillRectangle(&a.d2d(), self.p);
        }
    }
    fn scheda(&self, a: Area, fondo: u32, bordo: u32) {
        let r = D2D1_ROUNDED_RECT { rect: a.stretta(0.5).d2d(), radiusX: 4.0, radiusY: 4.0 };
        unsafe {
            self.p.SetColor(&colore(fondo));
            self.t.FillRoundedRectangle(&r, self.p);
            self.p.SetColor(&colore(bordo));
            self.t.DrawRoundedRectangle(&r, self.p, 1.0, None);
        }
    }
    fn contorno(&self, a: Area, c: u32) {
        unsafe {
            self.p.SetColor(&colore(c));
            self.t.DrawRectangle(&a.d2d(), self.p, 1.0, None);
        }
    }
    fn testo(&self, s: &str, f: &IDWriteTextFormat, a: Area, c: u32) {
        let u: Vec<u16> = s.encode_utf16().collect();
        unsafe {
            self.p.SetColor(&colore(c));
            self.t.DrawText(&u, f, &a.d2d(), self.p, D2D1_DRAW_TEXT_OPTIONS_CLIP | D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT, DWRITE_MEASURING_MODE_NATURAL);
        }
    }
}
