//! ac_driver/rust/ponte/src/lib.rs
//! ===============================
//! Il ponte tra il servizio in C e l'analisi in Rust: qui, e solo qui, c'è `unsafe`. Stesse firme e strutture dei `.h` del servizio,
//! con «R» al posto di «Iyac» finché il C resta come metro di confronto.
//! Funzioni coperte: SPEC D.18, D237
#![no_std]
#![allow(clippy::missing_safety_doc, reason = "le regole sono quelle dei .h del servizio")]

use core::slice::from_raw_parts;
use iyac_analisi::{pezzi, smbios, testi::Testo, torneo};

/// Un errore di programmazione chiude il servizio: per il server è un segnale mancante, mai un permesso in più.
#[panic_handler]
fn fermati(_: &core::panic::PanicInfo) -> ! {
    #[cfg(windows)]
    unsafe {
        core::arch::asm!("int 0x29", in("ecx") 7, options(noreturn))
    } // __fastfail(FAST_FAIL_FATAL_APP_EXIT)
    #[cfg(not(windows))]
    unsafe {
        core::arch::asm!("ud2", options(noreturn))
    }
}

/// I byte dati dal C; vuoto se il puntatore manca.
unsafe fn fetta<'a>(p: *const u8, n: usize) -> &'a [u8] {
    if p.is_null() { &[] } else { unsafe { from_raw_parts(p, n) } }
}

#[repr(C)]
pub struct CRam {
    modello: [u8; 41],
    seriale: [u8; 65],
    mb: u32,
}
#[repr(C)]
pub struct CEdid {
    valido: i32,
    modello: [u8; 8],
    seriale: [u8; 32],
    nome: [u8; 14],
}
#[repr(C)]
pub struct CBios {
    trovato: i32,
    t: [[u8; 64]; 3],
    maggiore: u32,
    minore: u32,
}
#[repr(C)]
pub struct CMsg {
    azione: i32,
    torneo: u64,
    build: [u8; 32],
    sessione: [u8; 32],
    scadenza: u64,
    nonce: [u8; 32],
    firma: [u8; 64],
    firmata: usize,
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn RSmbiosRam(t: *const u8, n: u32, out: *mut CRam, max: u32) -> u32 {
    let (tab, out) = unsafe { (fetta(t, n as usize), core::slice::from_raw_parts_mut(out, max as usize)) };
    let mut r = [pezzi::Ram { modello: Testo::VUOTO, seriale: Testo::VUOTO, mb: 0 }; 16];
    let quanti = out.len().min(16);
    let k = pezzi::ram(tab, &mut r[..quanti]);
    for (o, r) in out.iter_mut().zip(&r[..k]) {
        *o = CRam { modello: r.modello.b, seriale: r.seriale.b, mb: r.mb }
    }
    k as u32
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn RSmbiosCpuUguale(t: *const u8, n: u32, firma: u32) -> i32 {
    pezzi::cpu_uguale(unsafe { fetta(t, n as usize) }, firma)
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn REdidLeggi(t: *const u8, n: u32, out: *mut CEdid) {
    let mut c = CEdid { valido: 0, modello: [0; 8], seriale: [0; 32], nome: [0; 14] };
    if let Some(e) = pezzi::edid(unsafe { fetta(t, n as usize) }) {
        c.valido = e.valido.into();
        c.modello[..7].copy_from_slice(&e.modello);
        c.nome = e.nome.b;
        if let Some((num, testo)) = e.seriale {
            for i in 0..8 {
                c.seriale[i] = b"0123456789ABCDEF"[(num >> (28 - 4 * i) & 15) as usize]
            }
            c.seriale[8] = b':';
            c.seriale[9..9 + testo.n].copy_from_slice(testo.s());
        }
    }
    unsafe { out.write(c) }
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn REdidStruttura(t: *const u8, n: u32, out: *mut [u8; 1024]) -> u32 {
    pezzi::edid_struttura(unsafe { fetta(t, n as usize) }, unsafe { &mut *out }) as u32
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn RSchermiConvalida(t: *const u8, n: u32) -> i32 {
    pezzi::schermi_validi(unsafe { fetta(t, n as usize) }).into()
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn RNvmeSalute(t: *const u8, n: u32, o: *mut u64, c: *mut u64, s: *mut u64) -> i32 {
    match pezzi::nvme(unsafe { fetta(t, n as usize) }) {
        Some((a, b, d)) => {
            unsafe {
                *o = a;
                *c = b;
                *s = d
            }
            1
        }
        None => 0,
    }
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn RSmbiosTipo0(t: *const u8, n: u32, out: *mut CBios) -> i32 {
    let r = smbios::tipo0(unsafe { fetta(t, n as usize) });
    let c = match &r {
        Some((t, a, b)) => CBios { trovato: 1, t: [t[0].b, t[1].b, t[2].b], maggiore: (*a).into(), minore: (*b).into() },
        None => CBios { trovato: 0, t: [[0; 64]; 3], maggiore: 255, minore: 255 },
    };
    unsafe { out.write(c) }
    r.is_some().into()
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn RTorneoLeggi(t: *const u8, n: usize, out: *mut CMsg) -> i32 {
    let Some(m) = torneo::leggi(unsafe { fetta(t, n) }) else { return 0 };
    unsafe {
        out.write(CMsg {
            azione: m.azione,
            torneo: m.torneo,
            build: m.build,
            sessione: m.sessione,
            scadenza: m.scadenza,
            nonce: m.nonce,
            firma: m.firma,
            firmata: m.firmata,
        })
    }
    1
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn RTorneoControlla(
    m: *const CMsg,
    azione: i32,
    id: u64,
    build: *const [u8; 32],
    sessione: *const [u8; 32],
    nonce: *const [u8; 32],
    ora: u64,
) -> i32 {
    let (m, build, sessione, nonce) = unsafe { (&*m, &*build, &*sessione, nonce.as_ref()) };
    let m = torneo::Messaggio {
        azione: m.azione,
        torneo: m.torneo,
        build: m.build,
        sessione: m.sessione,
        scadenza: m.scadenza,
        nonce: m.nonce,
        firma: m.firma,
        firmata: m.firmata,
    };
    torneo::controlla(&m, &torneo::Atteso { azione, torneo: id, build, sessione, nonce, ora }).map_or_else(|r| r as i32, |()| 0)
}
