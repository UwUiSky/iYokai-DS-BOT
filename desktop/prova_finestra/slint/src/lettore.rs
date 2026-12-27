//! desktop/prova_finestra/slint/src/lettore.rs
//! ===========================================
//! Il video sta in una finestra a parte con WebView2 (wry), nata solo quando serve e chiusa con la finestra.
//! Funzioni coperte: D237 (#189)

use std::{cell::RefCell, rc::Rc};

use slint::{CloseRequestResponse, ComponentHandle};
use wry::{Rect, WebView, WebViewBuilder, dpi::{PhysicalPosition, PhysicalSize}};

use crate::{FinestraLettore, dati};

pub struct Lettore {
    vista: Option<WebView>,
    finestra: FinestraLettore,
    timer: slint::Timer,
}

pub fn apri(posto: &Rc<RefCell<Option<Lettore>>>) {
    let url = dati::argomento("--lettore").unwrap_or_else(|| "https://player.twitch.tv/?channel=twitch&parent=localhost".into());
    let Ok(finestra) = FinestraLettore::new() else { return };
    let _ = finestra.show();
    let p = posto.clone();
    finestra.window().on_close_requested(move || {
        let p = p.clone();
        slint::Timer::single_shot(std::time::Duration::ZERO, move || drop(p.borrow_mut().take()));
        CloseRequestResponse::HideWindow
    });
    *posto.borrow_mut() = Some(Lettore { vista: None, finestra, timer: slint::Timer::default() });
    // La finestra vera nasce al primo giro degli eventi: la vista si attacca subito dopo e segue la misura della finestra.
    let p = posto.clone();
    if let Some(l) = posto.borrow().as_ref() {
        l.timer.start(slint::TimerMode::Repeated, std::time::Duration::from_millis(50), move || {
            let mut p = p.borrow_mut();
            let Some(l) = p.as_mut() else { return };
            let m = l.finestra.window().size();
            let area = Rect { position: PhysicalPosition::new(0, 0).into(), size: PhysicalSize::new(m.width, m.height).into() };
            match &l.vista {
                Some(v) => { let _ = v.set_bounds(area); }
                None => {
                    let origine = url.clone();
                    l.vista = WebViewBuilder::new()
                        .with_url(&url)
                        .with_bounds(area)
                        .with_navigation_handler(move |dove| dove == origine)
                        .build_as_child(&l.finestra.window().window_handle())
                        .ok();
                }
            }
        });
    }
}
