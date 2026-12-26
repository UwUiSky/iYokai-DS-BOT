//! desktop/rust/nucleo/src/vecchia_installazione.rs
//! ================================================
//! Riconosce e toglie la vecchia installazione per utente, senza mai seguire un collegamento.
//! Funzioni coperte: D198, #179

use std::fs::{self, Metadata};
use std::path::{Path, PathBuf};

const ELEMENTI_MAX: usize = 20_000;

#[cfg(windows)]
fn rimanda_altrove(m: &Metadata) -> bool {
    use std::os::windows::fs::MetadataExt;
    const REPARSE_POINT: u32 = 0x400;
    m.file_attributes() & REPARSE_POINT != 0
}
#[cfg(not(windows))]
fn rimanda_altrove(m: &Metadata) -> bool {
    m.is_symlink()
}

/// Link simbolico o giunzione. Ciò che non si legge vale come collegamento: non si tocca.
pub fn e_collegamento(percorso: &Path) -> bool {
    fs::symlink_metadata(percorso).map_or(true, |m| rimanda_altrove(&m))
}

/// Una vera cartella con l'eseguibile di iYokai e il disinstallatore di Inno Setup.
pub fn e_di_iyokai(cartella: &Path) -> bool {
    let exe = ["iYokai.exe", "iYokaiDesktop.exe"].map(|n| cartella.join(n));
    !e_collegamento(cartella)
        && cartella.is_dir()
        && exe.iter().any(|e| e.is_file() && !e_collegamento(e))
        && cartella.join("unins000.exe").is_file()
}

/// Un file di sola lettura su Windows non si cancella: prima si toglie il segno.
#[cfg(windows)]
#[allow(clippy::permissions_set_readonly_false)] // solo Windows: lì toglie il segno «sola lettura» e nient'altro
fn togli_file(p: &Path) {
    if let Ok(m) = fs::symlink_metadata(p) {
        let mut permessi = m.permissions();
        permessi.set_readonly(false);
        let _ = fs::set_permissions(p, permessi);
    }
    let _ = fs::remove_file(p);
}
#[cfg(not(windows))]
fn togli_file(p: &Path) {
    let _ = fs::remove_file(p);
}

/// Un collegamento si toglie lui, mai ciò a cui punta. Ciò che non si cancella resta lì: si riprova al prossimo avvio.
pub fn togli_albero(cartella: &Path) {
    let (mut pila, mut cartelle, mut contati) = (vec![cartella.to_path_buf()], Vec::<PathBuf>::new(), 0);
    while let Some(corrente) = pila.pop() {
        let voci = fs::read_dir(&corrente);
        cartelle.push(corrente);
        for p in voci.into_iter().flatten().flatten().map(|v| v.path()) {
            contati += 1;
            if contati > ELEMENTI_MAX {
                return;
            }
            if e_collegamento(&p) {
                let _ = fs::remove_file(&p).or_else(|_| fs::remove_dir(&p)); // una giunzione si toglie come una cartella vuota
            } else if p.is_dir() {
                pila.push(p);
            } else {
                togli_file(&p);
            }
        }
    }
    for c in cartelle.iter().rev() {
        let _ = fs::remove_dir(c);
    }
}
