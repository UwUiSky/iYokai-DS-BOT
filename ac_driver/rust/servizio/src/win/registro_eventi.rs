//! ac_driver/rust/servizio/src/win/registro_eventi.rs
//! ==================================================
//! Il registro eventi «System» di Windows: si contano le voci di una ricerca, o se ne legge un solo valore di testo.
//! Funzioni coperte: D190, D205
use super::z;
use alloc::vec::Vec;
use windows_sys::Win32::System::EventLog::*;

struct Evt(EVT_HANDLE);
impl Drop for Evt {
    fn drop(&mut self) {
        // SAFETY: è nostro e si chiude una volta sola.
        unsafe { EvtClose(self.0) };
    }
}
fn da(h: EVT_HANDLE) -> Option<Evt> {
    (h != 0).then(|| Evt(h))
}
fn cerca(domanda: &[u16]) -> Option<Evt> {
    // SAFETY: testi chiusi da zero, registro di questo computer.
    da(unsafe { EvtQuery(0, z(larga!("System")), z(domanda), EvtQueryChannelPath | EvtQueryForwardDirection) })
}
/// Le prossime `N` voci, vuoto alla fine.
fn blocco<const N: usize>(q: &Evt) -> Vec<Evt> {
    let (mut v, mut n) = ([0; N], 0);
    // SAFETY: `N` è la grandezza vera del blocco; si prendono solo gli handle dati.
    let ok = unsafe { EvtNext(q.0, N as u32, v.as_mut_ptr(), 1000, 0, &mut n) != 0 };
    v[..if ok { (n as usize).min(N) } else { 0 }].iter().map(|&h| Evt(h)).collect()
}
/// Quante voci, fermandosi poco dopo `tetto`. `None` se il registro non si legge.
pub fn conta(domanda: &[u16], tetto: u64) -> Option<u64> {
    let (q, mut quante) = (cerca(domanda)?, 0);
    while quante < tetto {
        match blocco::<64>(&q).len() {
            0 => break,
            n => quante += n as u64,
        }
    }
    Some(quante)
}
/// Il valore di testo `percorso` delle prime voci (circa `tetto`), solo dove c'è ed è corto.
pub fn testi(domanda: &[u16], percorso: &[u16], tetto: usize, mut f: impl FnMut(&[u16])) {
    let percorsi = [z(percorso)];
    // SAFETY: un solo percorso, vivo per tutta la chiamata.
    let contesto = da(unsafe { EvtCreateRenderContext(1, percorsi.as_ptr(), EvtRenderContextValues) });
    let (Some(q), Some(contesto)) = (cerca(domanda), contesto) else { return };
    let mut visti = 0;
    while visti < tetto {
        let voci = blocco::<16>(&q);
        if voci.is_empty() {
            break;
        }
        visti += voci.len();
        for e in &voci {
            let mut b = [0u64; 128];
            let (mut usati, mut n) = (0, 0);
            let dim = size_of_val(&b) as u32;
            // SAFETY: blocco allineato con la sua grandezza vera; il testo sta dentro il blocco e si legge solo fin lì.
            unsafe {
                let p = b.as_mut_ptr();
                if EvtRender(contesto.0, e.0, EvtRenderEventValues, dim, p.cast(), &mut usati, &mut n) == 0 || n != 1 {
                    continue;
                }
                let v = p.cast::<EVT_VARIANT>().read();
                let (inizio, qui) = (p as usize, v.Anonymous.StringVal as usize);
                if v.Type != EvtVarTypeString as u32 || qui < inizio || qui >= inizio + dim as usize || qui % 2 != 0 {
                    continue;
                }
                let parole = core::slice::from_raw_parts(p.cast::<u16>(), dim as usize / 2);
                let testo = super::fino_a_zero(&parole[(qui - inizio) / 2..]);
                if testo.len() < 256 {
                    f(testo);
                }
            }
        }
    }
}
