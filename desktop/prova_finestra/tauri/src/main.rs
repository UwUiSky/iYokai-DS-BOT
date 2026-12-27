//! desktop/prova_finestra/tauri/src/main.rs
//! ========================================
//! Prototipo della finestra con Tauri (WebView2): pagina Avvisi, barra di Windows, lettore video in una finestra a parte.
//! `--leggera`: con la finestra chiusa nella barra la vista si distrugge, e rinasce quando si riapre.
//! Funzioni coperte: D237 (#189)
#![windows_subsystem = "windows"]

#[path = "../../comune/dati.rs"]
mod dati;

use std::sync::Mutex;

use dati::{Avviso, LINGUE, PAGINE, TIPI, Testi};
use serde::Serialize;
use tauri::{
    AppHandle, Manager, State, WebviewUrl, WebviewWindowBuilder, WindowEvent,
    menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
};

struct Dentro {
    avvisi: Vec<Avviso>,
    lingua: usize,
}

#[derive(Serialize)]
struct Riga {
    id: i64,
    titolo: String,
    quando: String,
    testo: String,
    letto: bool,
}

#[derive(Serialize)]
struct Parole {
    lingua: &'static str,
    pagine: Vec<String>,
    tipi: Vec<String>,
    titolo: String,
    aggiorna: String,
    apri: String,
    letto: String,
    tutti: String,
    vuoto: String,
}

#[derive(Serialize)]
struct Vista {
    testi: Parole,
    righe: Vec<Riga>,
}

type Stato<'a> = State<'a, Mutex<Dentro>>;

#[tauri::command]
fn stato(s: Stato, tipo: i32) -> Option<Vista> {
    let s = s.lock().ok()?;
    let testi = Testi::nuovi(LINGUE[s.lingua].0);
    let righe = s
        .avvisi
        .iter()
        .filter(|a| usize::try_from(tipo - 1).ok().and_then(|i| TIPI.get(i)).is_none_or(|t| a.tipo == *t))
        .map(|a| Riga { id: a.id, titolo: testi.titolo(a), quando: a.quando.clone(), testo: a.testo.clone(), letto: a.letto })
        .collect();
    let t = |k: &str| testi.t(k);
    Some(Vista {
        testi: Parole {
            lingua: LINGUE[s.lingua].0,
            pagine: PAGINE.iter().map(|p| t(&format!("nav_{p}"))).collect(),
            tipi: std::iter::once(t("avvisi_tutti")).chain(TIPI.iter().map(|p| t(&format!("tipo_{p}")))).collect(),
            titolo: t("avvisi_titolo"),
            aggiorna: t("avvisi_aggiorna"),
            apri: t("avvisi_apri"),
            letto: t("avvisi_letto"),
            tutti: t("avvisi_tutti_letti"),
            vuoto: t("avvisi_vuoto"),
        },
        righe,
    })
}

#[tauri::command]
fn segna(s: Stato, id: Option<i64>) {
    if let Ok(mut s) = s.lock() {
        s.avvisi.iter_mut().filter(|a| id.is_none_or(|i| a.id == i)).for_each(|a| a.letto = true);
    }
}

#[tauri::command]
fn lingua(s: Stato) {
    if let Ok(mut s) = s.lock() {
        s.lingua = (s.lingua + 1) % LINGUE.len();
    }
}

#[tauri::command]
async fn guarda(app: AppHandle) {
    lettore(&app);
}

fn lettore(app: &AppHandle) {
    let url = dati::argomento("--lettore").unwrap_or_else(|| "https://player.twitch.tv/?channel=twitch&parent=localhost".into());
    let Ok(url) = url.parse::<tauri::Url>() else { return };
    let origine = url.clone();
    let _ = WebviewWindowBuilder::new(app, "lettore", WebviewUrl::External(url))
        .title("iYokai Lettore Tauri")
        .inner_size(1100.0, 680.0)
        .min_inner_size(480.0, 360.0)
        .on_navigation(move |dove| *dove == origine)
        .build();
}

fn finestra(app: &AppHandle) {
    if let Some(f) = app.get_webview_window("main") {
        let _ = f.show();
        let _ = f.set_focus();
        return;
    }
    let _ = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
        .title("iYokai Prova Tauri")
        .inner_size(980.0, 640.0)
        .min_inner_size(640.0, 420.0)
        .background_color(tauri::window::Color(7, 7, 11, 255))
        .on_navigation(|dove| matches!(dove.host_str(), Some("tauri.localhost") | Some("localhost")))
        .build();
}

fn main() {
    let leggera = std::env::args().any(|a| a == "--leggera");
    let app = tauri::Builder::default()
        .manage(Mutex::new(Dentro { avvisi: dati::avvisi(), lingua: 0 }))
        .invoke_handler(tauri::generate_handler![stato, segna, lingua, guarda])
        .setup(|app| {
            let t = Testi::nuovi("it");
            let apri = MenuItem::with_id(app, "apri", t.t("tray_apri"), true, None::<&str>)?;
            let nd = CheckMenuItem::with_id(app, "nd", t.t("tray_non_disturbare"), true, false, None::<&str>)?;
            let esci = MenuItem::with_id(app, "esci", t.t("tray_esci"), true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&apri, &nd, &PredefinedMenuItem::separator(app)?, &esci])?;
            let mut barra = TrayIconBuilder::new().menu(&menu).show_menu_on_left_click(false).tooltip(t.t("tray_nessun_avviso"));
            if let Some(i) = app.default_window_icon() {
                barra = barra.icon(i.clone());
            }
            barra
                .on_menu_event(|app, e| match e.id.as_ref() {
                    "apri" => finestra(app),
                    "esci" => app.exit(0),
                    _ => {}
                })
                .on_tray_icon_event(|b, e| {
                    if let TrayIconEvent::Click { button: MouseButton::Left, button_state: MouseButtonState::Up, .. } = e {
                        finestra(b.app_handle());
                    }
                })
                .build(app)?;
            if !std::env::args().any(|a| a == "--nascosto") {
                finestra(app.handle());
            }
            if dati::argomento("--lettore").is_some() {
                let app = app.handle().clone();
                std::thread::spawn(move || {
                    std::thread::sleep(std::time::Duration::from_millis(500));
                    lettore(&app);
                });
            }
            Ok(())
        })
        .on_window_event(move |f, e| {
            if let WindowEvent::CloseRequested { api, .. } = e
                && f.label() == "main"
                && !leggera
            {
                api.prevent_close();
                let _ = f.hide();
            }
        })
        .build(tauri::generate_context!());
    if let Ok(app) = app {
        app.run(|_, e| {
            if let tauri::RunEvent::ExitRequested { code: None, api, .. } = e {
                api.prevent_exit(); // senza finestre resta la barra
            }
        });
    }
}
