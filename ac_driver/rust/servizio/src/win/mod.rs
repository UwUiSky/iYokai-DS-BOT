//! ac_driver/rust/servizio/src/win/mod.rs
//! ======================================
//! L'unico posto del servizio con `unsafe`: chiamate a Windows dietro funzioni sicure. Ogni handle si chiude da solo.
//! Funzioni coperte: D237

/// Testo largo con lo zero in fondo. Solo ASCII: è per i nomi scritti nel codice.
macro_rules! larga {
    ($s:expr) => {{
        const N: usize = $s.len() + 1;
        const L: [u16; N] = {
            let (s, mut l, mut i) = ($s.as_bytes(), [0u16; N], 0);
            while i < s.len() {
                assert!(s[i] < 0x80);
                l[i] = s[i] as u16;
                i += 1;
            }
            l
        };
        const R: &[u16] = &L;
        R
    }};
}

pub mod cancella;
pub mod cripto;
pub mod dispositivi;
pub mod domande;
pub mod driver;
pub mod file;
pub mod filo;
mod ingresso;
pub mod oggetti;
pub mod pipe;
pub mod processi;
pub mod protocollo;
pub mod registro;
pub mod registro_eventi;
pub mod rete;
pub mod sc;
pub mod se_stesso;
pub mod sistema;
pub mod tpm;
pub mod uefi;
pub mod wmi;

use alloc::boxed::Box;
use alloc::vec::Vec;
use core::alloc::{GlobalAlloc, Layout};
use windows_sys::Win32::Foundation::{CloseHandle, GetLastError, HANDLE, INVALID_HANDLE_VALUE, SetLastError};
use windows_sys::Win32::System::Memory::{GetProcessHeap, HEAP_ZERO_MEMORY, HeapAlloc, HeapFree, HeapReAlloc};

struct Heap;

// SAFETY: lo heap del processo dà blocchi allineati a 16 byte su x64; un allineamento più grande si rifiuta.
unsafe impl GlobalAlloc for Heap {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        if l.align() > 16 { core::ptr::null_mut() } else { unsafe { HeapAlloc(GetProcessHeap(), 0, l.size()).cast() } }
    }
    unsafe fn alloc_zeroed(&self, l: Layout) -> *mut u8 {
        if l.align() > 16 {
            core::ptr::null_mut()
        } else {
            unsafe { HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, l.size()).cast() }
        }
    }
    unsafe fn dealloc(&self, p: *mut u8, _: Layout) {
        unsafe { HeapFree(GetProcessHeap(), 0, p.cast()) };
    }
    unsafe fn realloc(&self, p: *mut u8, _: Layout, n: usize) -> *mut u8 {
        unsafe { HeapReAlloc(GetProcessHeap(), 0, p.cast(), n).cast() }
    }
}

#[global_allocator]
static HEAP: Heap = Heap;

/// Un errore interno chiude il processo subito, senza messaggi: nessun dato esce.
#[panic_handler]
fn panico(_: &core::panic::PanicInfo) -> ! {
    // SAFETY: `__fastfail(FAST_FAIL_FATAL_APP_EXIT)`, l'uscita immediata prevista da Windows.
    unsafe { core::arch::asm!("int 0x29", in("ecx") 7u32, options(noreturn, nostack)) }
}

/// Dati semplici: ogni combinazione di bit è valida e non c'è spazio vuoto tra i campi.
/// # Safety
/// Va scritto solo per strutture `repr(C)` di soli interi senza riempimento.
pub unsafe trait Dati: Copy + 'static {}

pub fn nuovo<T: Dati>() -> Box<T> {
    // SAFETY: `Dati` ammette il valore tutto a zero.
    unsafe { Box::<T>::new_zeroed().assume_init() }
}
pub fn byte<T: Dati>(v: &T) -> &[u8] {
    // SAFETY: niente riempimento, quindi ogni byte è scritto.
    unsafe { core::slice::from_raw_parts(core::ptr::from_ref(v).cast(), size_of::<T>()) }
}
pub fn byte_mut<T: Dati>(v: &mut T) -> &mut [u8] {
    // SAFETY: come sopra, e ogni byte scritto lascia un valore valido.
    unsafe { core::slice::from_raw_parts_mut(core::ptr::from_mut(v).cast(), size_of::<T>()) }
}

/// Cancella davvero i byte: il compilatore non può togliere la scrittura.
pub fn azzera(b: &mut [u8]) {
    for x in b {
        // SAFETY: riferimento valido preso dalla fetta.
        unsafe { core::ptr::write_volatile(x, 0) };
    }
    core::sync::atomic::compiler_fence(core::sync::atomic::Ordering::SeqCst);
}

pub fn errore() -> u32 {
    // SAFETY: nessun argomento.
    unsafe { GetLastError() }
}
pub fn imposta_errore(e: u32) {
    // SAFETY: nessun puntatore.
    unsafe { SetLastError(e) }
}

/// Un handle del kernel, chiuso quando non serve più.
pub struct Handle(HANDLE);
// SAFETY: un handle vale in ogni filo del processo.
unsafe impl Send for Handle {}
// SAFETY: come sopra.
unsafe impl Sync for Handle {}
impl Handle {
    pub(in crate::win) fn da(h: HANDLE) -> Option<Self> {
        (!h.is_null() && h != INVALID_HANDLE_VALUE).then(|| Self(h))
    }
    pub(in crate::win) fn h(&self) -> HANDLE {
        self.0
    }
}
impl Drop for Handle {
    fn drop(&mut self) {
        // SAFETY: è nostro e si chiude una volta sola.
        unsafe { CloseHandle(self.0) };
    }
}

/// Il testo fino allo zero.
pub fn fino_a_zero(s: &[u16]) -> &[u16] {
    &s[..s.iter().position(|&c| c == 0).unwrap_or(s.len())]
}
/// Attacca più pezzi (ognuno fino al suo zero) e chiude con uno zero.
pub fn unisci(pezzi: &[&[u16]]) -> Vec<u16> {
    let mut r = Vec::new();
    for p in pezzi {
        r.extend_from_slice(fino_a_zero(p));
    }
    r.push(0);
    r
}
/// Un testo ASCII come testo largo, con lo zero in fondo.
pub fn larghi(s: &str) -> Vec<u16> {
    s.bytes().chain([0]).map(u16::from).collect()
}
/// Il puntatore da dare a Windows: senza lo zero in fondo il programma si ferma.
pub(in crate::win) fn z(s: &[u16]) -> *const u16 {
    assert!(s.last() == Some(&0));
    s.as_ptr()
}
fn minuscola(c: u16) -> u16 {
    if (0x41..=0x5A).contains(&c) { c + 0x20 } else { c }
}
/// Uguali senza distinguere le maiuscole dell'alfabeto inglese.
pub fn uguali(a: &[u16], b: &[u16]) -> bool {
    a.len() == b.len() && a.iter().zip(b).all(|(&a, &b)| minuscola(a) == minuscola(b))
}
pub fn inizia(a: &[u16], prefisso: &[u16]) -> bool {
    let p = fino_a_zero(prefisso);
    a.len() >= p.len() && uguali(&a[..p.len()], p)
}
/// ASCII: ciò che non lo è diventa «?».
pub fn ascii(s: &[u16]) -> Vec<u8> {
    fino_a_zero(s).iter().map(|&c| if c < 0x80 { c as u8 } else { b'?' }).collect()
}
