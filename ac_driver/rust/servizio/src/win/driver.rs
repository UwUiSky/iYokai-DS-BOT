//! ac_driver/rust/servizio/src/win/driver.rs
//! =========================================
//! Il canale col driver: solo domande e risposte a dimensione fissa. Un solo handle per tutto il processo.
//! Con `finto` (solo per le prove) le risposte vengono dal file indicato da IYAC_FINTO.
//! Funzioni coperte: D165, D237
use super::protocollo::{ABI, PROTEGGI, Risposta};
use super::{Dati, byte, byte_mut, nuovo};
use alloc::boxed::Box;

/// Una domanda senza dati in ingresso.
pub fn leggi<R: Risposta>() -> Option<Box<R>> {
    domanda(&[])
}
pub fn leggi_con<I: Dati, R: Risposta>(i: &I) -> Option<Box<R>> {
    domanda(byte(i))
}
/// La risposta vale solo se è lunga quanto deve e la sua testa lo conferma.
fn domanda<R: Risposta>(i: &[u8]) -> Option<Box<R>> {
    let mut r = nuovo::<R>();
    let avuti = canale::chiedi(R::CODICE, i, byte_mut(&mut *r))?;
    let t = r.testa();
    (avuti == size_of::<R>() && t.byte as usize == avuti && t.versione == ABI).then_some(r)
}
pub fn proteggi() -> bool {
    canale::chiedi(PROTEGGI, &[], &mut []).is_some()
}
pub use canale::{apri, chiudi};

#[cfg(not(feature = "finto"))]
mod canale {
    use crate::win::z;
    use core::ptr::{null, null_mut};
    use core::sync::atomic::{AtomicPtr, Ordering};
    use windows_sys::Win32::Foundation::{CloseHandle, GENERIC_READ, GENERIC_WRITE, INVALID_HANDLE_VALUE};
    use windows_sys::Win32::Storage::FileSystem::{CreateFileW, FILE_ATTRIBUTE_NORMAL, OPEN_EXISTING};
    use windows_sys::Win32::System::IO::DeviceIoControl;

    static CANALE: AtomicPtr<core::ffi::c_void> = AtomicPtr::new(null_mut());

    pub fn apri() -> bool {
        // SAFETY: percorso chiuso da zero.
        let h = unsafe {
            let nome = z(larga!(r"\\.\iYokaiAc"));
            CreateFileW(nome, GENERIC_READ | GENERIC_WRITE, 0, null(), OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, null_mut())
        };
        if h == INVALID_HANDLE_VALUE {
            return false;
        }
        chiudi();
        CANALE.store(h, Ordering::Release);
        true
    }
    /// Si chiama quando nessun altro filo usa il driver.
    pub fn chiudi() {
        let h = CANALE.swap(null_mut(), Ordering::AcqRel);
        if !h.is_null() {
            // SAFETY: preso dallo scambio, quindi si chiude una volta sola.
            unsafe { CloseHandle(h) };
        }
    }
    pub fn chiedi(codice: u32, i: &[u8], o: &mut [u8]) -> Option<usize> {
        let h = CANALE.load(Ordering::Acquire);
        let mut avuti = 0;
        // SAFETY: puntatori e lunghezze dalle stesse fette; il driver è METHOD_BUFFERED.
        let ok = !h.is_null()
            && unsafe {
                let (pi, po) = (i.as_ptr().cast(), o.as_mut_ptr().cast());
                DeviceIoControl(h, codice, pi, i.len() as u32, po, o.len() as u32, &mut avuti, null_mut()) != 0
            };
        ok.then_some(avuti as usize)
    }
}

#[cfg(feature = "finto")]
mod canale {
    use crate::win::{file, filo::Blocco};
    use alloc::vec::Vec;

    /// Il file: voci `codice, byte in ingresso, byte in uscita` (u32) e poi i dati.
    static RISPOSTE: Blocco<Vec<u8>> = Blocco::nuovo(Vec::new());

    pub fn apri() -> bool {
        let Some(dati) = file::variabile(larga!("IYAC_FINTO")).and_then(|p| file::intero(&p, 1 << 26)) else { return false };
        RISPOSTE.con(|r| *r = dati);
        true
    }
    pub fn chiudi() {
        RISPOSTE.con(Vec::clear);
    }
    pub fn chiedi(codice: u32, i: &[u8], o: &mut [u8]) -> Option<usize> {
        RISPOSTE.con(|r| {
            let mut resto = &r[..];
            while let Some((testa, dopo)) = resto.split_first_chunk::<12>() {
                let n = |da: usize| u32::from_le_bytes([testa[da], testa[da + 1], testa[da + 2], testa[da + 3]]);
                let (entra, esce) = (n(4) as usize, n(8) as usize);
                let (dato, dopo) = dopo.split_at_checked(entra)?;
                let (risposta, dopo) = dopo.split_at_checked(esce)?;
                if n(0) == codice && dato == i {
                    o.get_mut(..esce)?.copy_from_slice(risposta);
                    return Some(esce);
                }
                resto = dopo;
            }
            None
        })
    }
}
