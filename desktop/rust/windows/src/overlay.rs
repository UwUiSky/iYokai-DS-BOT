//! desktop/rust/windows/src/overlay.rs
//! ===================================
//! Il giro delle finestre sopra il gioco: affinità di cattura, trasparenza, copertura e una cattura di prova di cui si contano solo i
//! punti con colore. Nessuna immagine esce da qui.
//! Funzioni coperte: D188, D197, #189

use std::process;

use iyokai_nucleo::Errore;
use iyokai_nucleo::ac_overlay as nucleo;
use windows_sys::Win32::Graphics::Dwm::{DWMWA_CLOAKED, DwmGetWindowAttribute};
use windows_sys::Win32::Graphics::Gdi::{
    CLR_INVALID, CreateCompatibleBitmap, CreateCompatibleDC, DeleteDC, DeleteObject, GetDC, GetPixel, HDC, ReleaseDC,
    SelectObject,
};
use windows_sys::Win32::Storage::Xps::PrintWindow;
use windows_sys::Win32::UI::WindowsAndMessaging::{
    GWL_EXSTYLE, GetClassNameW, GetSystemMetrics, GetWindowDisplayAffinity, GetWindowLongPtrW, IsHungAppWindow,
    PW_RENDERFULLCONTENT, SM_CXSCREEN, SM_CYSCREEN,
};

use crate::finestre::{Finestra, NESSUNA, Rettangolo, eseguibile};
use crate::testo;

const CLASSE_MAX: usize = 64;
const RIGHE: i32 = 16;
const COLONNE: i32 = 24;

fn misure(r: Rettangolo) -> (i64, i64) {
    (i64::from(r[2]) - i64::from(r[0]), i64::from(r[3]) - i64::from(r[1]))
}

/// Quanti punti si leggono e quanti non sono neri, su una griglia fissa.
fn conta(memoria: HDC, larga: i32, alta: i32) -> (u32, u32) {
    let punti = (0..RIGHE).flat_map(|y| (0..COLONNE).map(move |x| (x, y)));
    let colori = punti.map(|(x, y)| {
        let (x, y) = (i64::from(x) * i64::from(larga - 1) / 23, i64::from(y) * i64::from(alta - 1) / 15);
        unsafe { GetPixel(memoria, x as i32, y as i32) }
    });
    colori
        .filter(|&c| c != CLR_INVALID)
        .fold((0, 0), |(tutti, colorati), c| (tutti + 1, colorati + u32::from(c & 0xFF_FFFF != 0)))
}

/// Windows ridisegna la finestra in memoria. `None` se non si può provare.
fn prova_cattura(f: Finestra) -> Option<(u32, u32)> {
    if unsafe { IsHungAppWindow(f.0) } != 0 {
        return None;
    }
    let (larga, alta) = misure(f.rettangolo()?);
    if larga < 8 || alta < 8 || larga.saturating_mul(alta) > nucleo::PUNTI_MAX {
        return None;
    }
    let (larga, alta) = (larga as i32, alta as i32);
    // SAFETY: ogni oggetto si controlla prima di usarlo e si libera nello stesso ordine in cui è stato preso, su ogni strada.
    unsafe {
        let schermo = GetDC(NESSUNA);
        if schermo.is_null() {
            return None;
        }
        let memoria = CreateCompatibleDC(schermo);
        let foglio = if memoria.is_null() { memoria } else { CreateCompatibleBitmap(schermo, larga, alta) };
        let mut esito = None;
        if !foglio.is_null() {
            let prima = SelectObject(memoria, foglio);
            if PrintWindow(f.0, memoria, PW_RENDERFULLCONTENT) != 0 {
                esito = Some(conta(memoria, larga, alta));
            }
            SelectObject(memoria, prima);
            DeleteObject(foglio);
        }
        if !memoria.is_null() {
            DeleteDC(memoria);
        }
        ReleaseDC(NESSUNA, schermo);
        esito
    }
}

/// Nascosta dal sistema (altro desktop virtuale, app sospesa).
fn velata(f: Finestra) -> bool {
    let mut v = 0u32;
    unsafe { DwmGetWindowAttribute(f.0, DWMWA_CLOAKED as u32, (&raw mut v).cast(), 4) == 0 && v != 0 }
}

fn affinita(f: Finestra) -> u32 {
    let mut a = 0;
    if unsafe { GetWindowDisplayAffinity(f.0, &mut a) } != 0 { a } else { 0 }
}

fn classe(f: Finestra) -> String {
    let mut b = [0; CLASSE_MAX];
    unsafe { GetClassNameW(f.0, b.as_mut_ptr(), CLASSE_MAX as i32) };
    testo(&b)
}

/// La finestra più grande del gioco; se non c'è si guarda tutto lo schermo principale.
fn area_del_gioco(tutte: &[Finestra], pid: u32) -> Option<Rettangolo> {
    let sue = tutte.iter().filter(|f| pid != 0 && f.pid() == pid && f.visibile()).filter_map(|f| f.rettangolo());
    let area = |r: &Rettangolo| misure(*r).0.saturating_mul(misure(*r).1);
    sue.filter(|r| area(r) > 0).fold(None, |prima, r| prima.filter(|p| area(p) >= area(&r)).or(Some(r)))
}

fn giudica(f: Finestra, gioco: Rettangolo, noti: &[nucleo::Programma]) -> Option<nucleo::Finestra> {
    if f.ridotta() || velata(f) {
        return None;
    }
    let (pid, copre, affinita) = (f.pid(), nucleo::copertura(f.rettangolo()?, gioco), affinita(f));
    let exe = eseguibile(pid).unwrap_or_else(|| "?".into());
    let stile = unsafe { GetWindowLongPtrW(f.0, GWL_EXSTYLE) } as i64;
    let flags = nucleo::flag_finestra(affinita, copre, stile, nucleo::programma_noto(noti, &exe).is_some());
    let hwnd = f.numero() as u64;
    nucleo::interessa(flags).then(|| nucleo::Finestra { hwnd, pid, flags, affinita, copre, cattura: -1, exe, classe: classe(f) })
}

/// Il giro intero, pronto da mandare al servizio dell'AC.
pub fn inventario(pid_gioco: u32, cattura: bool, noti: &[nucleo::Programma]) -> Result<Vec<u8>, Errore> {
    let tutte = Finestra::tutte();
    let visto = area_del_gioco(&tutte, pid_gioco);
    let gioco = visto.unwrap_or_else(|| unsafe { [0, 0, GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN)] });
    let esclusi = [pid_gioco, process::id()];
    let (mut tenute, mut scartate, mut catture) = (Vec::new(), 0, 0);
    for f in tutte.into_iter().filter(|f| !esclusi.contains(&f.pid()) && f.visibile()) {
        let Some(mut trovata) = giudica(f, gioco, noti) else { continue };
        if tenute.len() >= nucleo::FINESTRE_TENUTE {
            scartate += 1;
            continue;
        }
        if cattura && trovata.affinita != 0 && catture < nucleo::CATTURE_MAX {
            catture += 1;
            let (campioni, colorati) = prova_cattura(f).unzip();
            trovata.cattura = nucleo::esito_cattura(campioni.is_some(), campioni.unwrap_or(0), colorati.unwrap_or(0));
        }
        tenute.push(trovata);
    }
    let roaming = std::env::var_os("APPDATA").filter(|r| !r.is_empty());
    let lette = roaming.and_then(|r| nucleo::leggi_impostazioni(noti, r.as_ref()));
    nucleo::impacchetta(&nucleo::Inventario {
        gioco_visto: visto.is_some(),
        finestre: &tenute,
        voci: lette.as_ref().map_or(&[], |l| &l.0),
        lette: lette.is_some(),
        programma: lette.as_ref().map_or(-1, |l| l.1 as i32),
        scartate,
    })
}
