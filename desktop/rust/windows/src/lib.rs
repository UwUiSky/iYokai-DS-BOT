//! desktop/rust/windows/src/lib.rs
//! ===============================
//! Le chiamate a Windows di iYokai Desktop: tutto l'`unsafe` del programma sta qui, dietro funzioni sicure. Le regole (cosa tenere,
//! cosa rifiutare) stanno in `iyokai-nucleo`. Fuori da Windows questo pacchetto è vuoto.
//! Funzioni coperte: D237, #189
#![cfg(windows)]
#![deny(unsafe_op_in_unsafe_fn)]

pub mod cartelle;
pub mod finestre;
pub mod firma;
pub mod incolla;
pub mod input;
pub mod overlay;
pub mod pipe;
pub mod programmi;
pub mod registro;
pub mod schermi;

use std::ffi::OsStr;
use std::io;
use std::os::windows::ffi::OsStrExt;
use std::os::windows::io::{FromRawHandle, OwnedHandle};

use windows_sys::Win32::Foundation::{HANDLE, INVALID_HANDLE_VALUE};

/// Un testo per Windows, chiuso dallo zero.
fn largo(s: impl AsRef<OsStr>) -> Vec<u16> {
    s.as_ref().encode_wide().chain([0]).collect()
}

/// Il testo fino al primo zero.
fn testo(b: &[u16]) -> String {
    String::from_utf16_lossy(&b[..b.iter().position(|&c| c == 0).unwrap_or(b.len())])
}

/// `BOOL` di Windows: lo zero è un errore.
fn riuscito(esito: i32) -> io::Result<()> {
    if esito != 0 { Ok(()) } else { Err(io::Error::last_os_error()) }
}

/// Una maniglia che si chiude da sola.
///
/// # Safety
/// `h` viene da una funzione di Windows che ne dà la proprietà a chi chiama.
unsafe fn tieni(h: HANDLE) -> io::Result<OwnedHandle> {
    if h.is_null() || h == INVALID_HANDLE_VALUE {
        return Err(io::Error::last_os_error());
    }
    Ok(unsafe { OwnedHandle::from_raw_handle(h) })
}
