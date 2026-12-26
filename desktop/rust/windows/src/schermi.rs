//! desktop/rust/windows/src/schermi.rs
//! ===================================
//! Gli schermi accesi e le due letture DDC/CI di ogni monitor (capacità e numero del controllore). Non si scrive niente nei monitor.
//! Funzioni coperte: D235, #187, #189

use std::time::{Duration, Instant};

use iyokai_nucleo::ac_schermi::{self as nucleo, Voce};
use windows_sys::Win32::Devices::Display::{
    CapabilitiesRequestAndCapabilitiesReply, DestroyPhysicalMonitor, GetCapabilitiesStringLength,
    GetNumberOfPhysicalMonitorsFromHMONITOR, GetPhysicalMonitorsFromHMONITOR, GetVCPFeatureAndVCPFeatureReply, PHYSICAL_MONITOR,
};
use windows_sys::Win32::Foundation::{HANDLE, LPARAM, RECT};
use windows_sys::Win32::Graphics::Gdi::{
    DISPLAY_DEVICE_ACTIVE, DISPLAY_DEVICEW, EnumDisplayDevicesW, EnumDisplayMonitors, GetMonitorInfoW, HDC, HMONITOR,
    MONITORINFOEXW,
};
use windows_sys::Win32::UI::WindowsAndMessaging::EDD_GET_DEVICE_INTERFACE_NAME;
use windows_sys::core::BOOL;

use crate::testo;

/// Oltre, i monitor che restano non si leggono.
const TETTO: Duration = Duration::from_secs(20);
const CONTROLLORE: u8 = 0xC8;
const CAPACITA_MAX: u32 = 16_384;
const MONITOR_MAX: u32 = 32;

/// Gli ID dei monitor accesi su uno schermo: più di uno se l'immagine è duplicata.
fn identi(schermo: HMONITOR) -> Option<Vec<String>> {
    let mut info = MONITORINFOEXW::default();
    info.monitorInfo.cbSize = size_of::<MONITORINFOEXW>() as u32;
    if unsafe { GetMonitorInfoW(schermo, (&raw mut info).cast()) } == 0 {
        return None;
    }
    let leggi = |i| {
        let mut d = DISPLAY_DEVICEW { cb: size_of::<DISPLAY_DEVICEW>() as u32, ..Default::default() };
        let c_e = unsafe { EnumDisplayDevicesW(info.szDevice.as_ptr(), i, &mut d, EDD_GET_DEVICE_INTERFACE_NAME) };
        (c_e != 0).then_some(d)
    };
    let accesi = (0..MONITOR_MAX).map_while(leggi).filter(|d| d.StateFlags & DISPLAY_DEVICE_ACTIVE != 0);
    Some(accesi.map(|d| testo(&d.DeviceID)).collect())
}

fn schermi() -> Vec<(HMONITOR, Vec<String>)> {
    unsafe extern "system" fn aggiungi(h: HMONITOR, _: HDC, _: *mut RECT, trovati: LPARAM) -> BOOL {
        // SAFETY: è il puntatore a `trovati` qui sotto, vivo per tutta la durata di `EnumDisplayMonitors`.
        unsafe { &mut *(trovati as *mut Vec<HMONITOR>) }.push(h);
        1
    }
    let mut trovati = Vec::<HMONITOR>::new();
    unsafe { EnumDisplayMonitors(std::ptr::null_mut(), std::ptr::null(), Some(aggiungi), &raw mut trovati as LPARAM) };
    trovati.into_iter().filter_map(|h| Some((h, identi(h)?))).collect()
}

/// La maniglia del monitor vero, che si libera da sola.
struct Monitor(HANDLE);

impl Drop for Monitor {
    fn drop(&mut self) {
        unsafe { DestroyPhysicalMonitor(self.0) };
    }
}

impl Monitor {
    /// Solo se lo schermo ne ha uno: con l'immagine duplicata non si sa chi risponde.
    fn unico(schermo: HMONITOR) -> Option<Self> {
        let (mut n, mut uno) = (0, [PHYSICAL_MONITOR::default()]);
        if unsafe { GetNumberOfPhysicalMonitorsFromHMONITOR(schermo, &mut n) } == 0 || n != 1 {
            return None;
        }
        let preso = unsafe { GetPhysicalMonitorsFromHMONITOR(schermo, 1, uno.as_mut_ptr()) };
        (preso != 0).then(|| Self(uno[0].hPhysicalMonitor))
    }

    fn capacita(&self) -> Option<Vec<u8>> {
        let mut n = 0;
        if unsafe { GetCapabilitiesStringLength(self.0, &mut n) } == 0 || !(1..=CAPACITA_MAX).contains(&n) {
            return None;
        }
        let mut b = vec![0; n as usize];
        if unsafe { CapabilitiesRequestAndCapabilitiesReply(self.0, b.as_mut_ptr(), n) } == 0 {
            return None;
        }
        b.truncate(b.iter().position(|&c| c == 0).unwrap_or(b.len()));
        Some(b)
    }

    fn controllore(&self) -> Option<u32> {
        let (mut ora, mut massimo) = (0, 0);
        let letto = unsafe { GetVCPFeatureAndVCPFeatureReply(self.0, CONTROLLORE, std::ptr::null_mut(), &mut ora, &mut massimo) };
        (letto != 0).then_some(ora)
    }
}

/// Gli ID degli schermi accesi, in ordine. Veloce: risponde Windows, non i monitor.
pub fn collegati() -> Vec<String> {
    let mut tutti: Vec<String> = schermi().into_iter().flat_map(|s| s.1).collect();
    tutti.sort();
    tutti
}

fn leggi(schermo: HMONITOR, identi: &[String]) -> Option<Voce> {
    let [id] = identi else { return None };
    let monitor = Monitor::unico(schermo)?;
    nucleo::voce(id, monitor.capacita().as_deref(), monitor.controllore())
}

/// Una lettura di ogni monitor, pronta per il servizio dell'AC. Può durare secondi.
pub fn raccogli() -> Vec<u8> {
    let inizio = Instant::now();
    let in_tempo = schermi().into_iter().take_while(|_| inizio.elapsed() <= TETTO);
    nucleo::impacchetta(&in_tempo.filter_map(|(h, identi)| leggi(h, &identi)).collect::<Vec<_>>())
}
