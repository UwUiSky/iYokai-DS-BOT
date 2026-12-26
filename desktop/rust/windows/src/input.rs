//! desktop/rust/windows/src/input.rs
//! =================================
//! Un giro di Raw Input su mouse e controller. La tastiera non si registra mai; dei mouse si leggono solo tempi e spostamento (mai i
//! pulsanti), dei controller solo quanti rapporti arrivano (mai il contenuto).
//! Funzioni coperte: D197, #179, #189

use std::ptr::{null, null_mut};
use std::time::{Duration, Instant};

use iyokai_nucleo::ac_input::{Raccolta, T_GAMEPAD, T_MOUSE};
use windows_sys::Win32::Foundation::{HANDLE, HWND};
use windows_sys::Win32::UI::Input::{
    GetRawInputData, GetRawInputDeviceInfoW, HRAWINPUT, MOUSE_MOVE_ABSOLUTE, RAWHID, RAWINPUT, RAWINPUTDEVICE, RAWINPUTHEADER,
    RAWMOUSE, RID_INPUT, RIDEV_INPUTSINK, RIDEV_REMOVE, RIDI_DEVICENAME, RIM_TYPEHID, RIM_TYPEMOUSE, RegisterRawInputDevices,
};
use windows_sys::Win32::UI::WindowsAndMessaging::{
    CreateWindowExW, DestroyWindow, DispatchMessageW, HWND_MESSAGE, MSG, MsgWaitForMultipleObjects, PM_REMOVE, PeekMessageW,
    QS_ALLINPUT, WM_INPUT,
};
use windows_sys::w;

use crate::{riuscito, testo};

const NOME_MAX: usize = 512;
const RAPPORTO_MAX: usize = 1024;
const TESTA: usize = size_of::<RAWINPUTHEADER>();
const RAPPORTI_HID_MAX: u32 = 64;
/// Mouse, joystick e gamepad (pagina 1). La tastiera sarebbe 6 e qui non c'è.
const USI: [u16; 3] = [2, 4, 5];

fn nome(dispositivo: HANDLE) -> String {
    let (mut b, mut n) = ([0u16; NOME_MAX], NOME_MAX as u32);
    let letti = unsafe { GetRawInputDeviceInfoW(dispositivo, RIDI_DEVICENAME, b.as_mut_ptr().cast(), &mut n) };
    if letti == u32::MAX { String::new() } else { testo(&b[..NOME_MAX - 1]) }
}

/// La finestra solo messaggi e la registrazione: alla fine si tolgono da sole.
struct Ascolto(HWND);

fn registra(flag: u32, finestra: HWND) -> std::io::Result<()> {
    let voci = USI.map(|uso| RAWINPUTDEVICE { usUsagePage: 1, usUsage: uso, dwFlags: flag, hwndTarget: finestra });
    riuscito(unsafe { RegisterRawInputDevices(voci.as_ptr(), voci.len() as u32, size_of::<RAWINPUTDEVICE>() as u32) })
}

impl Ascolto {
    fn nuovo() -> std::io::Result<Self> {
        let f = unsafe { CreateWindowExW(0, w!("Static"), null(), 0, 0, 0, 0, 0, HWND_MESSAGE, null_mut(), null_mut(), null()) };
        riuscito((!f.is_null()).into())?;
        let ascolto = Self(f);
        registra(RIDEV_INPUTSINK, f)?;
        Ok(ascolto)
    }
}

impl Drop for Ascolto {
    fn drop(&mut self) {
        let _ = registra(RIDEV_REMOVE, null_mut());
        unsafe { DestroyWindow(self.0) };
    }
}

fn rapporto(raccolta: &mut Raccolta, quale: HRAWINPUT, ora_us: u64) {
    let (mut b, mut n) = ([0u64; RAPPORTO_MAX / 8], RAPPORTO_MAX as u32); // allineato per `RAWINPUT`
    let letti = unsafe { GetRawInputData(quale, RID_INPUT, b.as_mut_ptr().cast(), &mut n, TESTA as u32) };
    if letti == u32::MAX || (letti as usize) < TESTA {
        return;
    }
    // SAFETY: `b` è allineato, tutto inizializzato e più grande di `RAWINPUT`; quanti byte valgono lo dice `letti`.
    let dati = unsafe { &*b.as_ptr().cast::<RAWINPUT>() };
    let (corpo, dispositivo) = (letti as usize - TESTA, dati.header.hDevice);
    let chi = || (!dispositivo.is_null()).then(|| nome(dispositivo));
    match dati.header.dwType {
        RIM_TYPEMOUSE if corpo >= size_of::<RAWMOUSE>() => {
            let mouse = unsafe { &dati.data.mouse };
            let assoluto = mouse.usFlags & MOUSE_MOVE_ABSOLUTE != 0;
            let passo = if assoluto { (0, 0) } else { (mouse.lLastX, mouse.lLastY) };
            raccolta.aggiungi(dispositivo as u64, T_MOUSE, chi, ora_us, passo, 1);
        }
        RIM_TYPEHID if corpo >= std::mem::offset_of!(RAWHID, bRawData) => {
            let quanti = unsafe { dati.data.hid.dwCount }.min(RAPPORTI_HID_MAX);
            raccolta.aggiungi(dispositivo as u64, T_GAMEPAD, chi, ora_us, (0, 0), quanti);
        }
        _ => {}
    }
}

/// Un giro di `durata_ms`: i tempi e i movimenti di ogni dispositivo, pronti per il servizio dell'AC.
pub fn raccogli(durata_ms: u32) -> std::io::Result<Vec<u8>> {
    let _ascolto = Ascolto::nuovo()?;
    let (inizio, durata, mut raccolta) = (Instant::now(), Duration::from_millis(durata_ms.into()), Raccolta::default());
    while let Some(resta) = durata.checked_sub(inizio.elapsed()).filter(|r| !r.is_zero()) {
        unsafe { MsgWaitForMultipleObjects(0, null(), 0, resta.as_millis() as u32 + 1, QS_ALLINPUT) };
        let mut m = MSG::default();
        while unsafe { PeekMessageW(&mut m, null_mut(), 0, 0, PM_REMOVE) } != 0 {
            if m.message == WM_INPUT {
                rapporto(&mut raccolta, m.lParam as HRAWINPUT, inizio.elapsed().as_micros() as u64);
            }
            unsafe { DispatchMessageW(&m) }; // Windows libera qui la memoria del rapporto
        }
    }
    raccolta.risultato(durata_ms).ok_or_else(|| std::io::ErrorKind::InvalidInput.into())
}
