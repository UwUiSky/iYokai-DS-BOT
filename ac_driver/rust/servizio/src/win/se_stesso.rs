//! ac_driver/rust/servizio/src/win/se_stesso.rs
//! ============================================
//! Le misure del servizio su se stesso: debugger agganciato al nostro processo e codice in memoria uguale a quello del file.
//! Guarda solo se stesso, mai gli altri programmi, e in sola lettura.
//! Funzioni coperte: anti-manomissione del servizio
use super::Handle;
use super::file::{File, questo_exe};
use alloc::vec::Vec;
use core::ffi::c_void;
use core::ptr::null_mut;
use iyac_analisi::autocontrollo::{self as ac, Esito};
use windows_sys::Win32::Foundation::HANDLE;
use windows_sys::Win32::System::Diagnostics::Debug::*;
use windows_sys::Win32::System::LibraryLoader::{GetModuleHandleW, GetProcAddress};
use windows_sys::Win32::System::Memory::*;
use windows_sys::Win32::System::SystemServices::*;
use windows_sys::Win32::System::Threading::GetCurrentProcess;

const PORTA: u32 = 7;
const OGGETTO: u32 = 0x1E;
const FLAGS: u32 = 0x1F;
const SEZIONE_MAX: usize = 32 << 20;
const RILOCAZIONI_MAX: usize = 4 << 20;

type Interroga = unsafe extern "system" fn(HANDLE, u32, *mut c_void, u32, *mut u32) -> i32;

/// Gli indizi di un debugger agganciato a NOI (quattro domande a Windows).
pub fn debugger() -> u32 {
    let mut m = 0;
    let mut segna = |c: bool, bit: u32| m |= if c { bit } else { 0 };
    // SAFETY: domande sul nostro processo, uscite della grandezza dichiarata.
    unsafe {
        let noi = GetCurrentProcess();
        let mut remoto = 0;
        segna(IsDebuggerPresent() != 0, ac::DEBUGGER);
        segna(CheckRemoteDebuggerPresent(noi, &mut remoto) != 0 && remoto != 0, ac::DEBUG_REMOTO);
        let ntdll = GetModuleHandleW(super::z(larga!("ntdll.dll")));
        if ntdll.is_null() {
            return m;
        }
        let Some(f) = GetProcAddress(ntdll, c"NtQueryInformationProcess".as_ptr().cast()) else { return m };
        let interroga = core::mem::transmute::<unsafe extern "system" fn() -> isize, Interroga>(f);
        let mut n = 0;
        let mut porta = 0usize;
        let s = interroga(noi, PORTA, (&raw mut porta).cast(), size_of::<usize>() as u32, &mut n);
        segna(ac::porta_agganciata((s >= 0).then_some(porta)), ac::DEBUG_PORTA);
        let mut oggetto: HANDLE = null_mut();
        let s = interroga(noi, OGGETTO, (&raw mut oggetto).cast(), size_of::<HANDLE>() as u32, &mut n);
        if ac::oggetto_agganciato(s) {
            segna(true, ac::DEBUG_OGGETTO);
            drop(Handle::da(oggetto)); // la domanda ne aveva aperta una copia
        }
        let mut flags = 1u32;
        let s = interroga(noi, FLAGS, (&raw mut flags).cast(), 4, &mut n);
        segna(ac::flags_agganciati((s >= 0).then_some(flags)), ac::DEBUG_FLAGS);
    }
    m
}

/// L'immagine del nostro programma in memoria, letta solo dove le pagine ci sono davvero.
struct Immagine(*const u8);
impl Immagine {
    fn pezzo(&self, da: usize, n: usize) -> Option<&[u8]> {
        let inizio = self.0.wrapping_add(da);
        let mut qui = inizio as usize;
        let fine = qui.checked_add(n)?;
        while qui < fine {
            let mut m = MEMORY_BASIC_INFORMATION::default();
            // SAFETY: si chiede solo com'è fatta la memoria.
            if unsafe { VirtualQuery(qui as *const c_void, &mut m, size_of_val(&m)) } == 0
                || m.State != MEM_COMMIT
                || m.Protect == 0
                || m.Protect & (PAGE_NOACCESS | PAGE_GUARD) != 0
            {
                return None;
            }
            let dopo = (m.BaseAddress as usize).checked_add(m.RegionSize)?;
            if dopo <= qui {
                return None;
            }
            qui = dopo;
        }
        // SAFETY: tutte le pagine del pezzo sono presenti e leggibili; l'immagine resta caricata fino alla fine.
        Some(unsafe { core::slice::from_raw_parts(inizio, n) })
    }
}
fn n16(b: &[u8], da: usize) -> usize {
    usize::from(u16::from_le_bytes([b[da], b[da + 1]]))
}
fn n32(b: &[u8], da: usize) -> usize {
    u32::from_le_bytes([b[da], b[da + 1], b[da + 2], b[da + 3]]) as usize
}

/// I tratti di `[da, da + n)` che il caricatore ha riscritto spostando l'immagine. `None`: non si può dire.
fn rilocazioni(im: &Immagine, tabella: (usize, usize), immagine: usize, da: usize, n: usize) -> Option<Vec<(usize, usize)>> {
    let (dove, quanto) = tabella;
    let mut tratti = Vec::new();
    if dove == 0 || quanto == 0 {
        return Some(tratti);
    }
    if quanto > RILOCAZIONI_MAX || dove + quanto > immagine {
        return None;
    }
    let mut t = im.pezzo(dove, quanto)?;
    while t.len() >= 8 {
        let (pagina, blocco) = (n32(t, 0), n32(t, 4));
        if blocco < 8 || blocco > t.len() {
            return None;
        }
        for v in t[8..blocco].chunks_exact(2) {
            let v = n16(v, 0);
            let rva = pagina + (v & 0xFFF);
            let largo = match (v >> 12) as u32 {
                IMAGE_REL_BASED_ABSOLUTE => continue,
                IMAGE_REL_BASED_DIR64 => 8,
                IMAGE_REL_BASED_HIGHLOW => 4,
                _ if rva < da + n && rva + 8 > da => return None, // un tipo che non conosciamo dentro il nostro codice
                _ => continue,
            };
            if rva + largo <= da || rva >= da + n {
                continue;
            }
            if rva < da || rva + largo > da + n {
                return None; // a cavallo del bordo
            }
            tratti.push((rva - da, largo));
        }
        t = &t[blocco..];
    }
    Some(tratti)
}

/// Il codice in memoria è quello del file? `Diversa` solo se un byte fuori dalle rilocazioni è cambiato.
pub fn codice() -> Esito {
    integrita().unwrap_or(Esito::NonVerificabile)
}
fn integrita() -> Option<Esito> {
    // SAFETY: nessun nome: la base del nostro programma.
    let im = Immagine(unsafe { GetModuleHandleW(core::ptr::null()) }.cast());
    if im.0.is_null() {
        return None;
    }
    let dos = im.pezzo(0, 0x40)?;
    let pe = n32(dos, 0x3C);
    if n16(dos, 0) as u16 != IMAGE_DOS_SIGNATURE || !(1..=0x1000).contains(&pe) {
        return None;
    }
    let nt = im.pezzo(pe, 24 + 240)?;
    let (sezioni, opzionale) = (n16(nt, 6), n16(nt, 20));
    if n32(nt, 0) as u32 != IMAGE_NT_SIGNATURE
        || n16(nt, 24) as u16 != IMAGE_NT_OPTIONAL_HDR64_MAGIC
        || !(1..=96).contains(&sezioni)
    {
        return None;
    }
    let immagine = n32(nt, 24 + 56);
    let tabella = (n32(nt, 24 + 112 + 5 * 8), n32(nt, 24 + 112 + 5 * 8 + 4));
    let teste = im.pezzo(pe + 24 + opzionale, sezioni * 40)?;
    let file = File::leggi(&questo_exe()?)?;
    let (mut trovata, mut dubbio) = (false, false);
    for s in teste.chunks_exact(40) {
        let caratteristiche = n32(s, 36) as u32;
        let (da, n) = (n32(s, 12), n32(s, 8).min(n32(s, 16)));
        if caratteristiche & IMAGE_SCN_MEM_EXECUTE == 0 || caratteristiche & IMAGE_SCN_MEM_WRITE != 0 || n == 0 {
            continue;
        }
        trovata = true;
        match sezione(&im, &file, tabella, immagine, da, n, n32(s, 20)) {
            Some(Esito::Diversa) => return Some(Esito::Diversa),
            Some(Esito::Integra) => {}
            _ => dubbio = true,
        }
    }
    (trovata && !dubbio).then_some(Esito::Integra)
}
fn sezione(
    im: &Immagine,
    file: &File,
    tabella: (usize, usize),
    immagine: usize,
    da: usize,
    n: usize,
    nel_file: usize,
) -> Option<Esito> {
    if n > SEZIONE_MAX || da + n > immagine {
        return None;
    }
    let memoria = im.pezzo(da, n)?;
    let mut copia = alloc::vec![0; n];
    if !file.vai(nel_file as u64) || file.prendi(&mut copia)? != n {
        return None;
    }
    Some(ac::confronta(memoria, &copia, &rilocazioni(im, tabella, immagine, da, n)?))
}
