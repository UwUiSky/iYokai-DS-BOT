//! desktop/prova_finestra/nativo/src/main.rs
//! =========================================
//! Prototipo della finestra scritto direttamente su Windows, senza strumenti: messaggi, tastiera, mouse, filtro di Windows.
//! `--software` disegna col processore; di base decide Direct2D (scheda grafica, se c'è).
//! Funzioni coperte: D237 (#189)
#![windows_subsystem = "windows"]

mod barra;
#[path = "../../comune/dati.rs"]
mod dati;
#[cfg(feature = "lettore")]
mod lettore;
mod vista;
mod voce;

use std::cell::{Cell, RefCell};

use dati::PAGINE;
use vista::{ALTA_RIGA, Azione, NAV, Pezzo, Vista};
use windows::{
    Win32::{
        Foundation::*,
        Graphics::{Dwm::*, Gdi::*},
        System::{Com::*, LibraryLoader::GetModuleHandleW},
        UI::{Accessibility::UiaReturnRawElementProvider, Controls::*, HiDpi::*, Input::KeyboardAndMouse::*, WindowsAndMessaging::*},
    },
    core::{HSTRING, PCWSTR, Result, w},
};

const GUARDA: u32 = WM_APP + 2;
const WM_MOUSELEAVE: u32 = 0x02A3;

thread_local! {
    static VISTA: RefCell<Option<Vista>> = const { RefCell::new(None) };
    static ND: Cell<bool> = const { Cell::new(false) };
    static FONDO: Cell<HBRUSH> = const { Cell::new(HBRUSH(std::ptr::null_mut())) };
    static RINATA: Cell<u32> = const { Cell::new(0) }; // Esplora risorse è ripartito: l'icona va rimessa
}

/// Lo stato, se nessun altro lo sta usando: Windows può richiamarci mentre stiamo già lavorando.
pub fn con<T>(f: impl FnOnce(&mut Vista) -> T) -> Option<T> {
    VISTA.with(|v| v.try_borrow_mut().ok()?.as_mut().map(f))
}

// ------------------------------------------------ azioni (mouse, tastiera e lettori di schermo passano tutti di qui)
pub fn scegli_pagina(i: usize) {
    con(|v| {
        v.pagina = i.min(PAGINE.len() - 1);
        v.sopra = None;
        if !matches!(v.fuoco, Some(Pezzo::Nav)) {
            v.fuoco = Some(Pezzo::Nav);
        }
        v.disponi();
        v.ridisegna();
    });
    sistema_filtro(false);
}

pub fn scegli_riga(i: usize) {
    con(|v| {
        if i < v.visibili.len() {
            v.scelto = Some(i);
            v.fuoco = Some(Pezzo::Elenco);
            v.mostra_riga(i);
            v.ridisegna();
        }
    });
}

pub fn esegui(i: usize) {
    let Some(Some(azione)) = con(|v| v.bottoni.get(i).map(|b| b.0).filter(|&a| v.attivo(a))) else { return };
    let testi = con(|v| {
        let scelto = v.scelto.and_then(|i| v.visibili.get(i).copied());
        match azione {
            Azione::Aggiorna => v.filtra(),
            Azione::Apri | Azione::Letto => { if let Some(n) = scelto { v.avvisi[n].letto = true; } }
            Azione::Tutti => v.avvisi.iter_mut().for_each(|a| a.letto = true),
            Azione::Lingua => v.cambia_lingua(),
            Azione::Tema => v.chiaro = !v.chiaro,
            Azione::Lettore => unsafe { let _ = PostMessageW(Some(v.finestra), GUARDA, WPARAM(0), LPARAM(0)); },
        }
        v.disponi();
        v.ridisegna();
    });
    if testi.is_some() && matches!(azione, Azione::Lingua | Azione::Tema) {
        sistema_filtro(true);
        colora();
    }
    aggiorna_barra(false);
}

fn aggiorna_barra(nuova: bool) {
    let d = con(|v| {
        let n = v.non_letti();
        (v.finestra, if n > 0 { v.testi.t("tray_non_letti").replace("{n}", &n.to_string()) } else { v.testi.t("tray_nessun_avviso") }, n)
    });
    if let Some((f, t, n)) = d {
        barra::mostra(f, &t, n, nuova);
    }
}

/// Il filtro è una casella a discesa di Windows: si sposta con la finestra, e con `testi` rilegge le voci.
fn sistema_filtro(testi: bool) {
    let Some((c, s, vedi, tipo, voci)) = con(|v| (v.combo, v.scala, v.pagina == 1, v.tipo, if testi { v.tipi() } else { vec![] })) else { return };
    unsafe {
        if testi {
            SendMessageW(c, CB_RESETCONTENT, None, None);
            for t in voci {
                SendMessageW(c, CB_ADDSTRING, None, Some(LPARAM(HSTRING::from(t).as_ptr() as isize)));
            }
            SendMessageW(c, CB_SETCURSEL, Some(WPARAM(tipo)), None);
            let come = LOGFONTW { lfHeight: (-13.0 * s) as i32, lfQuality: CLEARTYPE_QUALITY, ..Default::default() };
            let mut come = come;
            for (a, b) in come.lfFaceName.iter_mut().zip("Segoe UI".encode_utf16()) {
                *a = b;
            }
            let vecchio = SendMessageW(c, WM_GETFONT, None, None);
            SendMessageW(c, WM_SETFONT, Some(WPARAM(CreateFontIndirectW(&come).0 as usize)), Some(LPARAM(1)));
            let _ = DeleteObject(HGDIOBJ(vecchio.0 as *mut _));
            SendMessageW(c, CB_SETITEMHEIGHT, Some(WPARAM(usize::MAX)), Some(LPARAM((24.0 * s) as isize)));
        }
        let p = |x: f32| (x * s) as i32;
        let _ = SetWindowPos(c, None, p(NAV + 30.0), p(71.0), p(150.0), p(400.0), SWP_NOZORDER | SWP_NOACTIVATE);
        let _ = ShowWindow(c, if vedi { SW_SHOWNA } else { SW_HIDE });
    }
}

/// Barra del titolo e filtro seguono il tema.
fn colora() {
    let Some((f, c, chiaro, sup)) = con(|v| (v.finestra, v.combo, v.chiaro, v.tema().superficie)) else { return };
    let scuro = windows::core::BOOL::from(!chiaro);
    unsafe {
        let _ = DwmSetWindowAttribute(f, DWMWA_USE_IMMERSIVE_DARK_MODE, std::ptr::from_ref(&scuro).cast(), 4);
        let _ = SetWindowTheme(c, if chiaro { w!("CFD") } else { w!("DarkMode_CFD") }, None);
        let vecchio = FONDO.replace(CreateSolidBrush(gdi(sup)));
        let _ = DeleteObject(vecchio.into());
    }
}

fn gdi(c: u32) -> COLORREF {
    COLORREF((c & 0xff) << 16 | c & 0xff00 | c >> 16)
}

// ------------------------------------------------ tastiera
/// Tab gira tra menu, filtro, pulsanti ed elenco. Il filtro è una finestra di Windows: gli si passa il fuoco vero.
fn prossimo(indietro: bool) {
    let Some((f, c, filtro)) = con(|v| unsafe {
        let mut giro = vec![Some(Pezzo::Nav)];
        if v.pagina == 1 {
            giro.push(None); // il filtro
        }
        giro.extend((0..v.bottoni.len()).filter(|&i| v.attivo(v.bottoni[i].0)).map(|i| Some(Pezzo::Bottone(i))));
        if v.pagina == 1 {
            giro.push(Some(Pezzo::Elenco));
        }
        let ora = if GetFocus() == v.combo { None } else { v.fuoco.or(Some(Pezzo::Elenco)) };
        let i = giro.iter().position(|&g| g == ora).unwrap_or(0);
        let n = giro.len();
        v.fuoco = giro[(i + if indietro { n - 1 } else { 1 }) % n];
        v.fuoco_visibile = true;
        v.ridisegna();
        (v.finestra, v.combo, v.fuoco.is_none())
    }) else { return };
    unsafe {
        let _ = SetFocus(Some(if filtro { c } else { f }));
    }
    if let Some(Some(p)) = con(|v| v.fuoco) {
        voce::annuncia(p);
    }
}

fn tasto(k: VIRTUAL_KEY) {
    let Some((fuoco, pagina, scelto, righe)) = con(|v| {
        v.fuoco_visibile = true;
        v.ridisegna();
        (v.fuoco, v.pagina, v.scelto, v.visibili.len())
    }) else { return };
    let passo: isize = match k {
        VK_DOWN => 1,
        VK_UP => -1,
        VK_NEXT => 8,
        VK_PRIOR => -8,
        VK_HOME => -(1 << 30),
        VK_END => 1 << 30,
        _ => 0,
    };
    let va = |da: Option<usize>, n: usize| da.map_or(0, |i| (i as isize + passo).clamp(0, n as isize - 1) as usize);
    match fuoco {
        Some(Pezzo::Nav) if passo != 0 => {
            let i = va(Some(pagina), PAGINE.len());
            scegli_pagina(i);
            voce::annuncia(Pezzo::Voce(i));
        }
        Some(Pezzo::Elenco) if passo != 0 && righe > 0 => {
            let i = va(scelto, righe);
            scegli_riga(i);
            voce::annuncia(Pezzo::Riga(i));
        }
        Some(Pezzo::Elenco) if k == VK_RETURN => esegui(1),
        Some(Pezzo::Bottone(i)) if k == VK_RETURN || k == VK_SPACE => esegui(i),
        _ => {}
    }
}

// ------------------------------------------------ mouse
fn punto(l: LPARAM) -> (f32, f32) {
    (f32::from(l.0 as i16), f32::from((l.0 >> 16) as i16))
}

fn premuto(x: f32, y: f32) {
    let p = con(|v| {
        let (x, y) = (x / v.scala, y / v.scala);
        v.fuoco_visibile = false;
        if let Some((guida, k)) = v.cursore().filter(|c| c.0.dentro(x, y)) {
            let presa = if k.dentro(x, y) { y - k.y } else { k.a / 2.0 };
            v.trascina = Some(presa + guida.y);
            unsafe { SetCapture(v.finestra) };
            return None;
        }
        v.sotto(x, y)
    });
    trascinato(y);
    match p.flatten() {
        Some(Pezzo::Voce(i)) => scegli_pagina(i),
        Some(Pezzo::Riga(i)) => scegli_riga(i),
        Some(Pezzo::Bottone(i)) => {
            con(|v| v.fuoco = Some(Pezzo::Bottone(i)));
            esegui(i);
        }
        _ => {}
    }
}

fn trascinato(y: f32) {
    con(|v| {
        if let (Some(presa), Some((guida, k))) = (v.trascina, v.cursore()) {
            v.scorri = ((y / v.scala - presa) / (guida.a - k.a) * v.massimo()).clamp(0.0, v.massimo());
            v.ridisegna();
        }
    });
}

fn mosso(x: f32, y: f32) {
    trascinato(y);
    con(|v| {
        let ora = v.sotto(x / v.scala, y / v.scala).filter(|p| matches!(p, Pezzo::Voce(_) | Pezzo::Bottone(_)));
        if ora != v.sopra {
            v.sopra = ora;
            v.ridisegna();
            let mut t = TRACKMOUSEEVENT { cbSize: size_of::<TRACKMOUSEEVENT>() as u32, dwFlags: TME_LEAVE, hwndTrack: v.finestra, dwHoverTime: 0 };
            let _ = unsafe { TrackMouseEvent(&mut t) };
        }
    });
}

// ------------------------------------------------ la finestra
fn apri(f: HWND) {
    unsafe {
        let _ = ShowWindow(f, SW_SHOW);
        let _ = SetForegroundWindow(f);
    }
}

unsafe extern "system" fn messaggi(f: HWND, m: u32, w: WPARAM, l: LPARAM) -> LRESULT {
    unsafe {
        match m {
            WM_PAINT => {
                con(|v| v.disegna());
                let _ = ValidateRect(Some(f), None);
            }
            WM_ERASEBKGND => return LRESULT(1),
            WM_SIZE if w.0 as u32 != SIZE_MINIMIZED => {
                con(|v| { v.misura(); v.ridisegna(); });
            }
            WM_DPICHANGED => {
                let r = *(l.0 as *const RECT);
                let _ = SetWindowPos(f, None, r.left, r.top, r.right - r.left, r.bottom - r.top, SWP_NOZORDER | SWP_NOACTIVATE);
                con(|v| v.misura());
                sistema_filtro(true);
            }
            WM_GETMINMAXINFO => {
                let s = GetDpiForWindow(f).max(96) as i32;
                (*(l.0 as *mut MINMAXINFO)).ptMinTrackSize = POINT { x: 760 * s / 96, y: 420 * s / 96 };
            }
            WM_LBUTTONDOWN => {
                let _ = SetFocus(Some(f));
                let (x, y) = punto(l);
                premuto(x, y);
            }
            WM_LBUTTONDBLCLK => {
                let (x, y) = punto(l);
                premuto(x, y);
                if matches!(con(|v| v.sotto(x / v.scala, y / v.scala)), Some(Some(Pezzo::Riga(_)))) {
                    esegui(1);
                }
            }
            WM_LBUTTONUP => {
                con(|v| if v.trascina.take().is_some() { v.ridisegna(); });
                let _ = ReleaseCapture();
            }
            WM_MOUSEMOVE => {
                let (x, y) = punto(l);
                mosso(x, y);
            }
            WM_MOUSELEAVE => {
                con(|v| { v.sopra = None; v.ridisegna(); });
            }
            WM_MOUSEWHEEL => {
                con(|v| {
                    if v.pagina == 1 {
                        v.scorri = (v.scorri - f32::from((w.0 >> 16) as i16) / 120.0 * ALTA_RIGA * 1.5).clamp(0.0, v.massimo());
                        v.ridisegna();
                    }
                });
            }
            WM_KEYDOWN => tasto(VIRTUAL_KEY(w.0 as u16)),
            WM_COMMAND if (w.0 >> 16) as u32 == CBN_SELCHANGE => {
                let i = SendMessageW(HWND(l.0 as *mut _), CB_GETCURSEL, None, None).0.max(0) as usize;
                con(|v| { v.tipo = i; v.filtra(); v.disponi(); v.ridisegna(); });
            }
            WM_CTLCOLORLISTBOX | WM_CTLCOLOREDIT | WM_CTLCOLORSTATIC => {
                let c = con(|v| (v.tema().testo, v.tema().superficie)).unwrap_or((0xC8C4BC, 0x2A2928));
                let dc = HDC(w.0 as *mut _);
                SetTextColor(dc, gdi(c.0));
                SetBkColor(dc, gdi(c.1));
                return LRESULT(FONDO.get().0 as isize);
            }
            WM_GETOBJECT => {
                if let Some(r) = voce::rispondi(f, w, l) {
                    return r;
                }
                return DefWindowProcW(f, m, w, l);
            }
            barra::AVVISO => match l.0 as u32 & 0xffff {
                WM_LBUTTONUP => apri(f),
                WM_CONTEXTMENU => {
                    let Some(voci) = con(|v| ["tray_apri", "tray_non_disturbare", "tray_esci"].map(|k| v.testi.t(k))) else { return LRESULT(0) };
                    match barra::menu(f, voci, ND.get()) {
                        1 => apri(f),
                        2 => ND.set(!ND.get()),
                        3 => { let _ = DestroyWindow(f); }
                        _ => {}
                    }
                }
                _ => {}
            },
            #[cfg(feature = "lettore")]
            GUARDA => lettore::apri(),
            WM_CLOSE => {
                let _ = ShowWindow(f, SW_HIDE);
                con(|v| v.butta_la_tela());
            }
            WM_DESTROY => {
                barra::togli(f);
                UiaReturnRawElementProvider(f, WPARAM(0), LPARAM(0), None);
                PostQuitMessage(0);
            }
            _ if m == RINATA.get() && m != 0 => aggiorna_barra(true),
            _ => return DefWindowProcW(f, m, w, l),
        }
    }
    LRESULT(0)
}

fn main() -> Result<()> {
    unsafe {
        let _ = SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok()?;
        let qui: HINSTANCE = GetModuleHandleW(None)?.into();
        RINATA.set(RegisterWindowMessageW(w!("TaskbarCreated")));
        let classe = WNDCLASSW {
            style: CS_DBLCLKS,
            lpfnWndProc: Some(messaggi),
            hInstance: qui,
            hIcon: barra::icona(0),
            hCursor: LoadCursorW(None, IDC_ARROW)?,
            lpszClassName: w!("iYokaiProva"),
            ..Default::default()
        };
        RegisterClassW(&classe);
        VISTA.with(|v| -> Result<()> { *v.borrow_mut() = Some(Vista::nuova()?); Ok(()) })?;
        let s = GetDpiForSystem() as i32;
        let mut r = RECT { left: 0, top: 0, right: 980 * s / 96, bottom: 640 * s / 96 };
        AdjustWindowRectExForDpi(&mut r, WS_OVERLAPPEDWINDOW, false, WINDOW_EX_STYLE(0), s as u32)?;
        let (l, a) = (r.right - r.left, r.bottom - r.top);
        let f = CreateWindowExW(
            WINDOW_EX_STYLE(0), w!("iYokaiProva"), w!("iYokai Prova Nativa"), WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN, CW_USEDEFAULT, CW_USEDEFAULT, l, a, None, None, Some(qui), None,
        )?;
        let stile = WINDOW_STYLE(CBS_DROPDOWNLIST as u32 | CBS_HASSTRINGS as u32) | WS_CHILD | WS_VSCROLL;
        let c = CreateWindowExW(WINDOW_EX_STYLE(0), WC_COMBOBOXW, PCWSTR::null(), stile, 0, 0, 10, 10, Some(f), None, Some(qui), None)?;
        con(|v| { v.finestra = f; v.combo = c; v.misura(); });
        colora();
        sistema_filtro(true);
        aggiorna_barra(true);
        if !std::env::args().any(|a| a == "--nascosto") {
            apri(f);
        }
        if dati::argomento("--lettore").is_some() {
            SetTimer(Some(f), 1, 500, Some(guarda_dopo));
        }
        let mut m = MSG::default();
        while GetMessageW(&mut m, None, 0, 0).as_bool() {
            // Tab vale anche quando il fuoco è sul filtro, che da solo non lo saprebbe passare.
            if m.message == WM_KEYDOWN && m.wParam.0 as u16 == VK_TAB.0 && (m.hwnd == f || m.hwnd == c) {
                prossimo(GetKeyState(i32::from(VK_SHIFT.0)) < 0);
                continue;
            }
            let _ = TranslateMessage(&m);
            DispatchMessageW(&m);
        }
        VISTA.with(|v| v.borrow_mut().take()); // le interfacce si lasciano prima di chiudere COM
        CoUninitialize();
    }
    Ok(())
}

unsafe extern "system" fn guarda_dopo(f: HWND, _: u32, n: usize, _: u32) {
    unsafe {
        let _ = KillTimer(Some(f), n);
        let _ = PostMessageW(Some(f), GUARDA, WPARAM(0), LPARAM(0));
    }
}
