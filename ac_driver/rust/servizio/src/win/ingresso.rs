//! ac_driver/rust/servizio/src/win/ingresso.rs
//! ===========================================
//! L'ingresso del programma e l'avviso in chiaro contro il reverse engineering (D197), in una sua sezione.
//! Funzioni coperte: D197
use alloc::vec::Vec;
use core::ffi::{CStr, c_char, c_int};
use windows_sys::Win32::System::LibraryLoader::{LOAD_LIBRARY_SEARCH_SYSTEM32, SetDefaultDllDirectories};

/// La sezione serve anche alla pulizia per riconoscere i nostri file. `main` lo guarda, se no il linker lo toglie.
#[unsafe(link_section = ".iyavv")]
static AVVISO: [u8; include_bytes!("../avviso.txt").len()] = *include_bytes!("../avviso.txt");

// Senza la libreria standard di Rust le parti statiche del C si chiedono a mano: danno l'avvio, il cookie e la tabella CFG.
#[cfg(target_env = "msvc")]
#[link(name = "libcmt")]
#[link(name = "libvcruntime")]
#[link(name = "libucrt")]
unsafe extern "C" {}

#[unsafe(no_mangle)]
extern "C" fn main(n: c_int, argomenti: *const *const c_char) -> c_int {
    // SAFETY: niente DLL dalla cartella corrente o dal PATH; poi gli argomenti dati dall'avvio del C, vivi fino alla fine.
    let argomenti: Vec<&[u8]> = unsafe {
        SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32);
        (0..n as usize).map(|i| CStr::from_ptr(*argomenti.add(i)).to_bytes()).collect()
    };
    core::hint::black_box(&AVVISO);
    crate::inizio(&argomenti)
}
