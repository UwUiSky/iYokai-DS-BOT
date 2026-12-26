//! ac_driver/rust/servizio/src/win/filo.rs
//! =======================================
//! Fili, eventi e lucchetti (SRWLOCK).
//! Funzioni coperte: D237
use super::Handle;
use alloc::boxed::Box;
use core::cell::UnsafeCell;
use core::ffi::c_void;
use windows_sys::Win32::Foundation::WAIT_TIMEOUT;
use windows_sys::Win32::System::Threading::*;

/// Un dato con il suo lucchetto: si tocca solo dentro `con` o `leggi`.
pub struct Blocco<T> {
    lucchetto: UnsafeCell<SRWLOCK>,
    dato: UnsafeCell<T>,
}
// SAFETY: ogni accesso passa dal lucchetto.
unsafe impl<T: Send> Sync for Blocco<T> {}

impl<T> Blocco<T> {
    pub const fn nuovo(dato: T) -> Self {
        Self { lucchetto: UnsafeCell::new(SRWLOCK_INIT), dato: UnsafeCell::new(dato) }
    }
    /// Un filo alla volta. `f` non deve riprendere lo stesso lucchetto.
    pub fn con<R>(&self, f: impl FnOnce(&mut T) -> R) -> R {
        // SAFETY: lucchetto preso per intero e lasciato dopo (un errore interno chiude il processo, non esce da qui).
        unsafe {
            AcquireSRWLockExclusive(self.lucchetto.get());
            let r = f(&mut *self.dato.get());
            ReleaseSRWLockExclusive(self.lucchetto.get());
            r
        }
    }
}

/// Un evento a comando: resta acceso finché non lo si spegne.
pub struct Evento(pub(in crate::win) Handle);
impl Evento {
    pub fn nuovo() -> Option<Self> {
        // SAFETY: nessun nome e nessun descrittore.
        Handle::da(unsafe { CreateEventW(core::ptr::null(), 1, 0, core::ptr::null()) }).map(Self)
    }
    pub fn accendi(&self) {
        // SAFETY: handle valido.
        unsafe { SetEvent(self.0.h()) };
    }
    pub fn spegni(&self) {
        // SAFETY: handle valido.
        unsafe { ResetEvent(self.0.h()) };
    }
    /// Vero se il tempo è passato senza che l'evento si accendesse.
    pub fn passa(&self, ms: u32) -> bool {
        // SAFETY: handle valido.
        unsafe { WaitForSingleObject(self.0.h(), ms) == WAIT_TIMEOUT }
    }
}

struct Lavoro {
    ferma: Evento,
    fa: fn(&Evento),
}

/// Un filo che lavora finché non si butta via: allora lo si ferma e si aspetta che finisca.
pub struct Filo {
    filo: Handle,
    lavoro: Box<Lavoro>,
}
unsafe extern "system" fn ingresso(p: *mut c_void) -> u32 {
    // SAFETY: `p` è il `Lavoro` del `Filo`, che resta vivo finché questo filo non è finito.
    let l = unsafe { &*p.cast::<Lavoro>() };
    (l.fa)(&l.ferma);
    0
}
impl Filo {
    pub fn avvia(fa: fn(&Evento)) -> Option<Self> {
        let lavoro = Box::new(Lavoro { ferma: Evento::nuovo()?, fa });
        // SAFETY: il `Lavoro` vive in una `Box` che non si sposta.
        let h =
            unsafe { CreateThread(core::ptr::null(), 0, Some(ingresso), (&raw const *lavoro).cast(), 0, core::ptr::null_mut()) };
        Some(Self { filo: Handle::da(h)?, lavoro })
    }
}
impl Drop for Filo {
    fn drop(&mut self) {
        self.lavoro.ferma.accendi();
        // SAFETY: handle valido; si aspetta la fine, poi la memoria si può liberare.
        unsafe { WaitForSingleObject(self.filo.h(), INFINITE) };
    }
}

pub fn dormi(ms: u32) {
    // SAFETY: nessun puntatore.
    unsafe { Sleep(ms) }
}
