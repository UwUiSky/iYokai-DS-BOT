//! desktop/rust/windows/src/finestre.rs
//! ====================================
//! Finestre e programmi a cui appartengono. Mai i titoli, mai la memoria di altri processi.
//! Funzioni coperte: D188, D197, #189

use std::ptr::null_mut;

use windows_sys::Win32::Foundation::{HWND, LPARAM, RECT};
use windows_sys::Win32::Graphics::Gdi::{GetMonitorInfoW, MONITOR_DEFAULTTONEAREST, MONITORINFO, MonitorFromWindow};
use windows_sys::Win32::System::Threading::{
    OpenProcess, PROCESS_NAME_WIN32, PROCESS_QUERY_LIMITED_INFORMATION, QueryFullProcessImageNameW,
};
use windows_sys::Win32::UI::WindowsAndMessaging::{
    EnumWindows, GetForegroundWindow, GetWindowRect, GetWindowThreadProcessId, IsIconic, IsWindowVisible,
};
use windows_sys::core::BOOL;

use std::os::windows::io::AsRawHandle;

use crate::{testo, tieni};

const PERCORSO_MAX: usize = 1024;

/// Una finestra di Windows. Se intanto si è chiusa, Windows risponde con un errore: non è un puntatore da leggere.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Finestra(pub(crate) HWND);

pub type Rettangolo = [i32; 4];

pub(crate) fn lati(r: RECT) -> Rettangolo {
    [r.left, r.top, r.right, r.bottom]
}

impl Finestra {
    pub fn da_numero(n: isize) -> Self {
        Self(n as HWND)
    }

    pub fn numero(self) -> isize {
        self.0 as isize
    }

    pub fn in_primo_piano() -> Option<Self> {
        Some(unsafe { GetForegroundWindow() }).filter(|h| !h.is_null()).map(Self)
    }

    /// Tutte quelle principali, dalla più in alto.
    pub fn tutte() -> Vec<Self> {
        unsafe extern "system" fn aggiungi(h: HWND, trovate: LPARAM) -> BOOL {
            // SAFETY: è il puntatore a `trovate` qui sotto, vivo per tutta la durata di `EnumWindows`.
            unsafe { &mut *(trovate as *mut Vec<Finestra>) }.push(Finestra(h));
            1
        }
        let mut trovate = Vec::<Self>::new();
        unsafe { EnumWindows(Some(aggiungi), &raw mut trovate as LPARAM) };
        trovate
    }

    pub fn pid(self) -> u32 {
        let mut pid = 0;
        unsafe { GetWindowThreadProcessId(self.0, &mut pid) };
        pid
    }

    pub fn visibile(self) -> bool {
        unsafe { IsWindowVisible(self.0) != 0 }
    }

    pub fn ridotta(self) -> bool {
        unsafe { IsIconic(self.0) != 0 }
    }

    pub fn rettangolo(self) -> Option<Rettangolo> {
        let mut r = RECT::default();
        (unsafe { GetWindowRect(self.0, &mut r) } != 0).then_some(lati(r))
    }

    /// Copre tutto lo schermo su cui sta.
    pub fn a_schermo_intero(self) -> bool {
        let Some(f) = self.rettangolo() else { return false };
        let mut info = MONITORINFO { cbSize: size_of::<MONITORINFO>() as u32, ..Default::default() };
        if unsafe { GetMonitorInfoW(MonitorFromWindow(self.0, MONITOR_DEFAULTTONEAREST), &mut info) } == 0 {
            return false;
        }
        let m = lati(info.rcMonitor);
        f[0] <= m[0] && f[1] <= m[1] && f[2] >= m[2] && f[3] >= m[3]
    }
}

/// Il percorso dell'eseguibile di un processo.
pub fn percorso_del_processo(pid: u32) -> Option<String> {
    let processo = unsafe { tieni(OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid)) }.ok()?;
    let (mut b, mut n) = ([0; PERCORSO_MAX], PERCORSO_MAX as u32);
    let letto = unsafe { QueryFullProcessImageNameW(processo.as_raw_handle(), PROCESS_NAME_WIN32, b.as_mut_ptr(), &mut n) };
    (letto != 0).then(|| testo(&b))
}

/// Solo il nome del file, in minuscolo.
pub fn eseguibile(pid: u32) -> Option<String> {
    let percorso = percorso_del_processo(pid)?.to_lowercase();
    percorso.rsplit(['\\', '/']).next().filter(|n| !n.is_empty()).map(Into::into)
}

pub(crate) const NESSUNA: HWND = null_mut();
