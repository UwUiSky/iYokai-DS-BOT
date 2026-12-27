//! desktop/prova_finestra/nativo/src/barra.rs
//! ==========================================
//! L'icona nella barra di Windows, il suo menu e l'icona del marchio disegnata al volo (più piena se c'è da leggere).
//! Funzioni coperte: D237 (#189)

use windows::{
    Win32::{
        Foundation::{HWND, POINT},
        System::LibraryLoader::GetModuleHandleW,
        UI::{Shell::*, WindowsAndMessaging::*},
    },
    core::{HSTRING, PCWSTR, w},
};

pub const AVVISO: u32 = WM_APP + 1;
const NUMERO: u32 = 1;

pub fn icona(non_letti: usize) -> HICON {
    const LATO: usize = 32;
    let mut punti = [0u8; LATO * LATO * 4];
    let pieno = if non_letti > 0 { 9.0 } else { 5.0 };
    for (i, p) in punti.chunks_exact_mut(4).enumerate() {
        let (x, y) = ((i % LATO) as f32 - 15.5, (i / LATO) as f32 - 15.5);
        let d = (x * x + y * y).sqrt();
        let c: [u8; 4] = if d < pieno || (13.0..14.5).contains(&d) { [0x3A, 0x4A, 0xC2, 255] } else if d < 13.0 { [11, 7, 7, 255] } else { [0; 4] };
        p.copy_from_slice(&c);
    }
    let maschera = [0u8; LATO * LATO / 8];
    unsafe {
        let qui = GetModuleHandleW(None).ok().map(Into::into);
        CreateIcon(qui, LATO as i32, LATO as i32, 1, 32, maschera.as_ptr(), punti.as_ptr()).unwrap_or_default()
    }
}

/// Mette o aggiorna l'icona. L'icona vecchia si butta qui.
pub fn mostra(finestra: HWND, testo: &str, non_letti: usize, nuova: bool) {
    let i = icona(non_letti);
    let mut d = NOTIFYICONDATAW {
        cbSize: size_of::<NOTIFYICONDATAW>() as u32,
        hWnd: finestra,
        uID: NUMERO,
        uFlags: NIF_ICON | NIF_MESSAGE | NIF_TIP | NIF_SHOWTIP,
        uCallbackMessage: AVVISO,
        hIcon: i,
        ..Default::default()
    };
    for (a, b) in d.szTip.iter_mut().take(127).zip(testo.encode_utf16()) {
        *a = b;
    }
    d.Anonymous.uVersion = NOTIFYICON_VERSION_4;
    unsafe {
        let _ = Shell_NotifyIconW(if nuova { NIM_ADD } else { NIM_MODIFY }, &d);
        if nuova {
            let _ = Shell_NotifyIconW(NIM_SETVERSION, &d);
        }
        let _ = DestroyIcon(i);
    }
}

pub fn togli(finestra: HWND) {
    let d = NOTIFYICONDATAW { cbSize: size_of::<NOTIFYICONDATAW>() as u32, hWnd: finestra, uID: NUMERO, ..Default::default() };
    unsafe {
        let _ = Shell_NotifyIconW(NIM_DELETE, &d);
    }
}

/// Il menu di Windows vicino all'orologio. Torna 1 apri, 2 non disturbare, 3 esci, 0 niente.
pub fn menu(finestra: HWND, voci: [String; 3], nd: bool) -> i32 {
    let mut p = POINT::default();
    unsafe {
        let Ok(m) = CreatePopupMenu() else { return 0 };
        let voce = |n: usize, t: &str, come| {
            let _ = AppendMenuW(m, MF_STRING | come, n, PCWSTR(HSTRING::from(t).as_ptr()));
        };
        voce(1, &voci[0], MF_ENABLED);
        voce(2, &voci[1], if nd { MF_CHECKED } else { MF_UNCHECKED });
        let _ = AppendMenuW(m, MF_SEPARATOR, 0, w!(""));
        voce(3, &voci[2], MF_ENABLED);
        let _ = GetCursorPos(&mut p);
        let _ = SetForegroundWindow(finestra); // senza, il menu non si chiude cliccando fuori
        let scelta = TrackPopupMenu(m, TPM_RETURNCMD | TPM_RIGHTBUTTON, p.x, p.y, None, finestra, None);
        let _ = DestroyMenu(m);
        scelta.0
    }
}
