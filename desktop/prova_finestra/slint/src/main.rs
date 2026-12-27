//! desktop/prova_finestra/slint/src/main.rs
//! ========================================
//! Prototipo della finestra con Slint: pagina Avvisi, barra di Windows, lettore video (WebView2) in una finestra a parte.
//! Funzioni coperte: D237 (#189)
#![windows_subsystem = "windows"]

#[path = "../../comune/dati.rs"]
mod dati;
#[cfg(windows)]
mod lettore;

use std::{cell::RefCell, rc::Rc};

use dati::{Avviso, LINGUE, PAGINE, TIPI, Testi};
use slint::{CloseRequestResponse, ComponentHandle, Image, ModelRc, Rgba8Pixel, SharedPixelBuffer, SharedString, VecModel};

slint::include_modules!();

struct Stato {
    avvisi: Vec<Avviso>,
    visibili: Vec<usize>,
    testi: Testi,
    lingua: usize,
}

fn modello(voci: impl Iterator<Item = String>) -> ModelRc<SharedString> {
    ModelRc::new(VecModel::from(voci.map(SharedString::from).collect::<Vec<_>>()))
}

fn disegna(f: &Finestra, b: &Barra, s: &mut Stato) {
    let tipo = f.get_tipo();
    s.visibili = (0..s.avvisi.len()).filter(|&i| tipo <= 0 || s.avvisi[i].tipo == TIPI[tipo as usize - 1]).collect();
    let righe: Vec<Riga> = s.visibili.iter().map(|&i| &s.avvisi[i]).map(|a| Riga {
        id: a.id as i32,
        titolo: s.testi.titolo(a).into(),
        quando: a.quando.as_str().into(),
        testo: a.testo.as_str().into(),
        letto: a.letto,
    }).collect();
    f.set_vuoto(if righe.is_empty() { s.testi.t("avvisi_vuoto") } else { String::new() }.into());
    f.set_righe(ModelRc::new(VecModel::from(righe)));
    let n = s.avvisi.iter().filter(|a| !a.letto).count();
    b.set_figura(icona(n));
    b.set_aiuto(if n > 0 { s.testi.t("tray_non_letti").replace("{n}", &n.to_string()) } else { s.testi.t("tray_nessun_avviso") }.into());
}

fn ritraduci(f: &Finestra, b: &Barra, s: &mut Stato) {
    let tipo = f.get_tipo();
    let t = |k: &str| SharedString::from(s.testi.t(k));
    f.set_pagine(modello(PAGINE.iter().map(|p| s.testi.t(&format!("nav_{p}")))));
    f.set_tipi(modello(std::iter::once(s.testi.t("avvisi_tutti")).chain(TIPI.iter().map(|p| s.testi.t(&format!("tipo_{p}"))))));
    f.set_tipo(tipo);
    f.set_t_aggiorna(t("avvisi_aggiorna"));
    f.set_t_apri(t("avvisi_apri"));
    f.set_t_letto(t("avvisi_letto"));
    f.set_t_tutti(t("avvisi_tutti_letti"));
    b.set_t_apri(t("tray_apri"));
    b.set_t_nd(t("tray_non_disturbare"));
    b.set_t_esci(t("tray_esci"));
    titolo(f, s);
    disegna(f, b, s);
}

fn titolo(f: &Finestra, s: &Stato) {
    let p = f.get_pagina();
    f.set_titolo(if p == 1 { s.testi.t("avvisi_titolo") } else { s.testi.t(&format!("nav_{}", PAGINE[p as usize])) }.into());
}

/// Il cerchio del marchio, con un punto più grande quando c'è qualcosa da leggere.
fn icona(non_letti: usize) -> Image {
    const LATO: u32 = 32;
    let mut b = SharedPixelBuffer::<Rgba8Pixel>::new(LATO, LATO);
    for (i, p) in b.make_mut_slice().iter_mut().enumerate() {
        let (x, y) = ((i as u32 % LATO) as f32 - 15.5, (i as u32 / LATO) as f32 - 15.5);
        let d = (x * x + y * y).sqrt();
        let pieno = if non_letti > 0 { 9.0 } else { 5.0 };
        *p = match d {
            d if d < pieno || (13.0..14.5).contains(&d) => Rgba8Pixel::new(0xC2, 0x4A, 0x3A, 255),
            d if d < 13.0 => Rgba8Pixel::new(7, 7, 11, 255),
            _ => Rgba8Pixel::new(0, 0, 0, 0),
        };
    }
    Image::from_rgba8(b)
}

fn main() -> Result<(), slint::PlatformError> {
    let f = Finestra::new()?;
    let b = Barra::new()?;
    let s = Rc::new(RefCell::new(Stato { avvisi: dati::avvisi(), visibili: vec![], testi: Testi::nuovi("it"), lingua: 0 }));
    ritraduci(&f, &b, &mut s.borrow_mut());

    // Ogni azione riceve la finestra, la barra e lo stato; la finestra non sa nulla dei dati.
    macro_rules! azione {
        ($chi:ident . $su:ident, |$fi:ident, $ba:ident, $st:ident $(, $a:ident)*| $corpo:block) => {{
            let (f2, b2, s2) = (f.as_weak(), b.as_weak(), s.clone());
            $chi.$su(move |$($a),*| {
                let (Some($fi), Some($ba)) = (f2.upgrade(), b2.upgrade()) else { return };
                let _ = (&$fi, &$ba);
                #[allow(unused_mut)]
                let mut $st = s2.borrow_mut();
                $corpo
            });
        }};
    }
    azione!(f.on_filtro, |f, b, s, _i| { f.set_scelto(-1); disegna(&f, &b, &mut s) });
    azione!(f.on_aggiorna, |f, b, s| { disegna(&f, &b, &mut s) });
    azione!(f.on_pagina_cambiata, |f, _b, s, _i| { titolo(&f, &s) });
    azione!(f.on_letto, |f, b, s, i| { if let Some(&n) = s.visibili.get(i as usize) { s.avvisi[n].letto = true; } disegna(&f, &b, &mut s) });
    azione!(f.on_apri, |f, b, s, i| { if let Some(&n) = s.visibili.get(i as usize) { s.avvisi[n].letto = true; } disegna(&f, &b, &mut s) });
    azione!(f.on_tutti, |f, b, s| { s.avvisi.iter_mut().for_each(|a| a.letto = true); disegna(&f, &b, &mut s) });
    azione!(f.on_lingua, |f, b, s| {
        s.lingua = (s.lingua + 1) % LINGUE.len();
        s.testi = Testi::nuovi(LINGUE[s.lingua].0);
        ritraduci(&f, &b, &mut s)
    });
    let f2 = f.as_weak();
    b.on_apri(move || { if let Some(f) = f2.upgrade() { let _ = f.show(); } });
    b.on_esci(|| { let _ = slint::quit_event_loop(); });
    f.window().on_close_requested(|| CloseRequestResponse::HideWindow);

    #[cfg(windows)]
    let lettore = Rc::new(RefCell::new(None::<lettore::Lettore>));
    #[cfg(windows)]
    {
        let l = lettore.clone();
        f.on_guarda(move || lettore::apri(&l));
    }
    if dati::argomento("--lettore").is_some() {
        let f2 = f.as_weak();
        slint::Timer::single_shot(std::time::Duration::from_millis(500), move || { if let Some(f) = f2.upgrade() { f.invoke_guarda(); } });
    }
    b.show()?;
    if !std::env::args().any(|a| a == "--nascosto") { f.show()?; }
    slint::run_event_loop_until_quit()
}
